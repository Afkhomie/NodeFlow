"""Phase 1 TCP server: Pure transport validation layer."""

from __future__ import annotations
import base64
import socket
import threading
from typing import Callable

LogFn = Callable[[str], None]

MSG_HELLO = "HELLO"
MSG_OK = "OK"
MSG_REJECT = "REJECT"
MSG_AUDIO = "AUDIO"
MSG_VIDEO = "VIDEO"
MSG_QUALITY = "QUALITY"
MSG_AUDIO_FRAME = "AUDIO_FRAME"
MSG_VIDEO_FRAME = "VIDEO_FRAME"

def get_lan_ipv4() -> str:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect(("8.8.8.8", 80))
            ip = sock.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
        finally:
            sock.close()
    except OSError:
        pass
    try:
        host_ips = socket.gethostbyname_ex(socket.gethostname())[2]
        for ip in host_ips:
            if ip and not ip.startswith("127."):
                return ip
    except OSError:
        pass
    return "127.0.0.1"

class Phase1TcpServer:
    """Phase 1: strict line protocol with HELLO auth and control messages."""

    def __init__(self, port: int, pairing_code: str, log_fn: LogFn, on_client_paired: Callable[[], None] | None = None, on_audio_frame: Callable[[bytes], None] | None = None, on_video_frame: Callable[[bytes], None] | None = None, on_control: Callable[[str, str], None] | None = None) -> None:
        self._port = port
        self._pairing_code = pairing_code
        self._log = log_fn
        self._on_client_paired = on_client_paired
        self._on_audio_frame = on_audio_frame
        self._on_video_frame = on_video_frame
        self._on_control = on_control
        self._thread: threading.Thread | None = None
        self._frame_seq = 0
        self._server_socket: socket.socket | None = None
        self._stop_evt = threading.Event()
        self._ready_evt = threading.Event()
        self._lock = threading.Lock()
        self._active_client: socket.socket | None = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    @property
    def listening(self) -> bool:
        return self._ready_evt.is_set()

    @property
    def ready(self) -> threading.Event:
        return self._ready_evt

    def start(self) -> None:
        if self.running:
            return
        self._stop_evt.clear()
        self._ready_evt.clear()
        self._thread = threading.Thread(target=self._serve, name="NodeFlowPhase1TcpServer", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_evt.set()
        server_socket = self._server_socket
        self._server_socket = None
        if server_socket is not None:
            try:
                server_socket.close()
            except OSError:
                pass
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=2.0)
        self._thread = None
        self._ready_evt.clear()

    def _serve(self) -> None:
        lan_ip = get_lan_ipv4()
        try:
            server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_socket.bind(("0.0.0.0", self._port))
            server_socket.listen(5)
            server_socket.settimeout(0.5)
            self._server_socket = server_socket
        except OSError as exc:
            self._log(f"[NET-BIND-FAIL] 0.0.0.0:{self._port} reason={exc}")
            return

        self._ready_evt.set()
        self._log(f"[NET-LISTEN] host=0.0.0.0 port={self._port} lan={lan_ip} code=phase1")

        try:
            while not self._stop_evt.is_set():
                try:
                    client, peer = server_socket.accept()
                except socket.timeout:
                    continue
                except OSError:
                    break

                peer_addr = f"{peer[0]}:{peer[1]}"
                threading.Thread(
                    target=self._handle_client,
                    args=(client, peer_addr),
                    name=f"NodeFlowClient-{peer[1]}",
                    daemon=True,
                ).start()
        finally:
            self._ready_evt.clear()
            try:
                server_socket.close()
            except OSError:
                pass
            self._server_socket = None
            self._log("[NET-STOP] phase1 tcp server stopped")

    # Idle clients are reaped so dead sockets can't pin a handler thread forever.
    _IDLE_TIMEOUTS_BEFORE_CLOSE = 120  # ~2 min at 1s recv timeout

    def _handle_client(self, client: socket.socket, peer_addr: str) -> None:
        with client:
            client.settimeout(1.0)
            self._log(f"[CLIENT_CONNECTED] peer={peer_addr}")
            idle_timeouts = 0
            try:
                paired = False
                buffer = b""
                while not self._stop_evt.is_set():
                    try:
                        chunk = client.recv(4096)
                    except socket.timeout:
                        idle_timeouts += 1
                        if idle_timeouts >= self._IDLE_TIMEOUTS_BEFORE_CLOSE:
                            self._log(f"[CLIENT_IDLE_CLOSE] peer={peer_addr}")
                            break
                        continue
                    idle_timeouts = 0
                    if not chunk:
                        break
                    buffer += chunk
                    while b"\n" in buffer:
                        raw_line, buffer = buffer.split(b"\n", 1)
                        line = raw_line.strip()
                        if not line:
                            continue
                        text = line.decode("utf-8", errors="replace")
                        # Frame payloads are huge base64 blobs already summarized by [FRAME]; skip them.
                        if not text.startswith(("VIDEO_FRAME|", "AUDIO_FRAME|")):
                            self._log(f"[RECV] peer={peer_addr} msg={text[:120]}")
                        response, new_paired = self._handle_message(text, paired, peer_addr)
                        client.sendall((response + "\n").encode("utf-8"))
                        if new_paired and not paired:
                            self._claim_client(client, peer_addr)
                        paired = new_paired
                        is_frame = text.startswith(("VIDEO_FRAME|", "AUDIO_FRAME|"))
                        if not is_frame:
                            self._log(f"[RESP_SENT] peer={peer_addr} msg={response}")
            except OSError as exc:
                self._log(f"[RECV-FAIL] peer={peer_addr} reason={exc}")
            finally:
                self._release_client(client)

    def _claim_client(self, client: socket.socket, peer_addr: str) -> None:
        """Newest successful pairing takes over; previous client is dropped."""
        with self._lock:
            old = self._active_client
            self._active_client = client
        if old is not None and old is not client:
            self._log(f"[CLIENT_REPLACED] peer={peer_addr} dropped previous client")
            try:
                old.close()
            except OSError:
                pass

    def _release_client(self, client: socket.socket) -> None:
        with self._lock:
            if self._active_client is client:
                self._active_client = None

    def _handle_message(self, raw: str, paired: bool, peer_addr: str) -> tuple[str, bool]:
        try:
            msg_type, payload = raw.split("|", 1)
        except ValueError:
            self._log(f"[PROTO-REJECT] peer={peer_addr} reason=missing-separator")
            return f"{MSG_REJECT}|", False

        msg_type = msg_type.strip().upper()

        if msg_type == MSG_HELLO:
            code = payload.strip().upper()
            if code == self._pairing_code:
                self._log(f"[PAIR_OK] peer={peer_addr}")
                if self._on_client_paired:
                    self._on_client_paired()
                return f"{MSG_OK}|", True
            self._log(f"[PAIR_REJECT] peer={peer_addr} code={code}")
            return f"{MSG_REJECT}|", False

        if not paired:
            self._log(f"[PROTO-REJECT] peer={peer_addr} reason=not-paired type={msg_type}")
            return f"{MSG_REJECT}|", False

        if msg_type in {MSG_AUDIO, MSG_VIDEO, MSG_QUALITY}:
            self._log(f"[CONTROL] peer={peer_addr} type={msg_type} payload={payload}")
            if self._on_control:
                self._on_control(msg_type, payload)
            return f"{MSG_OK}|", True

        if msg_type == MSG_AUDIO_FRAME:
            try:
                decoded = base64.b64decode(payload, validate=True)
            except Exception:
                self._log(f"[PROTO-REJECT] peer={peer_addr} reason=bad-base64 type={msg_type}")
                return f"{MSG_REJECT}|", False
            self._frame_seq += 1
            if self._frame_seq % 30 == 1:
                self._log(f"[FRAME] peer={peer_addr} type={msg_type} bytes={len(decoded)}")
            if self._on_audio_frame:
                self._on_audio_frame(decoded)
            return f"{MSG_OK}|", True

        if msg_type == MSG_VIDEO_FRAME:
            try:
                decoded = base64.b64decode(payload, validate=True)
            except Exception:
                self._log(f"[PROTO-REJECT] peer={peer_addr} reason=bad-base64 type={msg_type}")
                return f"{MSG_REJECT}|", False
            self._frame_seq += 1
            if self._frame_seq % 30 == 1:
                self._log(f"[FRAME] peer={peer_addr} type={msg_type} bytes={len(decoded)}")
            if self._on_video_frame:
                self._on_video_frame(decoded)
            return f"{MSG_OK}|", True

        self._log(f"[PROTO-REJECT] peer={peer_addr} reason=unknown-type type={msg_type}")
        return f"{MSG_REJECT}|", False
