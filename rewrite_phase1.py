"""Rewrite phase1_tcp.py as pure transport layer."""

code = '''"""Phase 1 plain TCP LAN transport validation layer.

IMPORTANT: This is a PURE TRANSPORT LAYER that validates connectivity only.
- No message parsing
- No content validation
- No codes, formats, or protocol rules
- Any received bytes trigger an ACK response
- Never returns REJECT or any error response

Phase 2 (handshake, codes, pairing) will be implemented separately.
"""

from __future__ import annotations

import socket
import threading
from typing import Callable

LogFn = Callable[[str], None]


def get_lan_ipv4() -> str:
    """Best-effort LAN IPv4 address for QR generation."""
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
    """Phase 1: Pure transport layer that accepts any payload and acknowledges with ACK.
    
    No validation, no parsing, no rejection of any kind.
    Simply proves that TCP connectivity works end-to-end.
    """

    def __init__(
        self, 
        port: int, 
        pairing_code: str, 
        log_fn: LogFn, 
        on_client_paired: Callable[[], None] | None = None
    ) -> None:
        self._port = port
        self._pairing_code = pairing_code  # Unused in Phase 1 (kept for compatibility)
        self._log = log_fn
        self._on_client_paired = on_client_paired  # Unused in Phase 1
        self._thread: threading.Thread | None = None
        self._server_socket: socket.socket | None = None
        self._stop_evt = threading.Event()
        self._ready_evt = threading.Event()

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    @property
    def ready(self) -> threading.Event:
        return self._ready_evt

    def start(self) -> None:
        if self.running:
            return
        self._stop_evt.clear()
        self._ready_evt.clear()
        self._thread = threading.Thread(
            target=self._serve, 
            name="NodeFlowPhase1TcpServer", 
            daemon=True
        )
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
        """Accept connections and acknowledge any received data with ACK."""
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

                with client:
                    peer_addr = f"{peer[0]}:{peer[1]}"
                    client.settimeout(5.0)
                    self._log(f"[CLIENT_CONNECTED] peer={peer_addr}")

                    # Phase 1: Accept any raw bytes and always respond with ACK
                    try:
                        data = client.recv(4096)
                        if data:
                            self._log(
                                f"[RECV] peer={peer_addr} bytes={len(data)} "
                                f"payload={data!r}"
                            )
                            # Send ACK confirmation (no validation whatsoever)
                            client.sendall(b"ACK\\n")
                            self._log(f"[ACK_SENT] peer={peer_addr}")
                        else:
                            self._log(f"[RECV-EMPTY] peer={peer_addr} (client closed)")
                    except socket.timeout:
                        self._log(f"[RECV-TIMEOUT] peer={peer_addr}")
                    except OSError as exc:
                        self._log(f"[RECV-FAIL] peer={peer_addr} reason={exc}")

        finally:
            self._ready_evt.clear()
            try:
                server_socket.close()
            except OSError:
                pass
            self._server_socket = None
            self._log("[NET-STOP] phase1 tcp server stopped")
'''

with open('src/nodeflow/phase1_tcp.py', 'w') as f:
    f.write(code)

print("✅ Phase 1 TCP Server rewritten as pure transport layer")
