"""
TLS streaming server for LAN: framed JPEG video + float32 PCM audio at 44.1 kHz.

Runs asyncio in a daemon thread; invokes callbacks from the event loop thread.
Qt code should use signals/slots to hop to the GUI thread.

Transmission Optimization for E7500 + GMA 4500:
- TCP buffer tuning: SO_RCVBUF=128KB, SO_SNDBUF=128KB
- Frame skipping: Skip frames if processing lag > 100ms
- Jitter buffer: Audio PTS synchronization
- Metrics: Real-time FPS, bitrate, buffer health tracking
"""

from __future__ import annotations

import asyncio
import socket
import ssl
import struct
import threading
import time
from collections.abc import Callable
from typing import TYPE_CHECKING

from nodeflow.cert_util import ensure_streaming_certificates
from nodeflow.frame_processor import FrameProcessor
from nodeflow.audio_jitter_buffer import AudioJitterBuffer
from nodeflow.transmission_metrics import TransmissionMetrics
from nodeflow.phase1_tcp import get_lan_ipv4

# Optional: uvloop is a high-performance event loop (2-4x faster than default).
# Available on Linux/macOS. Falls back silently on Windows or if not installed.
try:
    import uvloop  # type: ignore[import-untyped]

    _HAS_UVLOOP = True
except ImportError:
    _HAS_UVLOOP = False

if TYPE_CHECKING:
    pass

LogFn = Callable[[str], None]
VideoFn = Callable[[bytes], None]
AudioFn = Callable[[bytes, int], None]
MetricsFn = Callable[[str], None]  # For reporting streaming metrics

MAGIC = b"NF01"
HEADER_STRUCT = struct.Struct("!4s BB H I")  # magic, ver, type, flags, len
HEADER_SIZE = HEADER_STRUCT.size

STREAM_VERSION = 2

# Client → server message types
MSG_VIDEO_JPEG = 1
MSG_AUDIO_F32 = 2
MSG_PAIR_REQUEST = 3
MSG_QUALITY_SET = 4
MSG_AUDIO_MUTE = 5
MSG_VIDEO_TOGGLE = 6

# Server → client message types
MSG_SERVER_ACK = 128
MSG_SERVER_ERROR = 129
MSG_SERVER_SHUTDOWN = 130
MSG_PAIR_ACCEPT = 131

# Error codes sent inside MSG_SERVER_ERROR payloads
ERR_BAD_VERSION = 1
ERR_PAYLOAD_TOO_LARGE = 2
ERR_RATE_LIMITED = 3
ERR_INVALID_PAIRING = 4

# Contract: mobile sends audio as float32 little-endian, sample_rate 44100 (see docs/protocol.md)
EXPECTED_SAMPLE_RATE = 44100

# Safety limits
MAX_PAYLOAD_SIZE = 2 * 1024 * 1024  # 2 MiB — protects against malformed / malicious frames
CLIENT_IDLE_TIMEOUT = 15.0  # seconds without any data → treat client as dead


def _build_server_frame(msg_type: int, flags: int, payload: bytes) -> bytes:
    """Build a server → client binary frame using the NF01 format."""
    return HEADER_STRUCT.pack(MAGIC, STREAM_VERSION, msg_type, flags, len(payload)) + payload


def _build_error_frame(error_code: int, message: str) -> bytes:
    """Build a MSG_SERVER_ERROR frame with a numeric code + UTF-8 message."""
    body = struct.pack("!H", error_code) + message.encode("utf-8", errors="replace")
    return _build_server_frame(MSG_SERVER_ERROR, 0, body)


def _build_shutdown_frame(message: str = "server stopping") -> bytes:
    """Build a MSG_SERVER_SHUTDOWN frame."""
    return _build_server_frame(MSG_SERVER_SHUTDOWN, 0, message.encode("utf-8", errors="replace"))


class StreamServer:
    """Binds ``0.0.0.0:port`` with TLS; one active streaming session (latest connection wins)."""

    def __init__(
        self,
        port: int,
        pairing_code: str,
        log_fn: LogFn,
        on_video_jpeg: VideoFn,
        on_audio_f32_payload: AudioFn,
        on_control_msg: Callable[[int, bytes], None] | None = None,
        on_client_paired: Callable[[], None] | None = None,
        on_metrics: MetricsFn | None = None,
    ) -> None:
        self._port = port
        self._pairing_code = pairing_code
        self._log = log_fn
        self._on_video = on_video_jpeg
        self._on_audio = on_audio_f32_payload
        self._on_control_msg = on_control_msg
        self._on_client_paired = on_client_paired
        self._on_metrics = on_metrics or (lambda msg: None)
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._server: asyncio.Server | None = None
        self._stop_evt = threading.Event()
        self.ready = threading.Event()

        # Transmission optimization
        self._frame_processor = FrameProcessor(max_buffer_frames=12)
        self._audio_jitter = AudioJitterBuffer()
        self._metrics = TransmissionMetrics(report_interval=5.0)
        
        # Quality control
        self._current_quality = "MED"  # Default quality
        self._target_fps = 30  # Default target FPS
        self._audio_chunk_index = 0

        # Active client tracking for graceful multi-client handling
        self._active_client_task: asyncio.Task | None = None
        self._active_client_writer: asyncio.StreamWriter | None = None
        self._active_client_lock = asyncio.Lock() if False else None  # created in loop thread

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        """Start the TLS server in a background thread."""
        if self.running:
            return
        self._stop_evt.clear()
        self.ready.clear()
        lan = get_lan_ipv4()
        try:
            crt, key = ensure_streaming_certificates(san_ips=[lan, "127.0.0.1"])
        except Exception as e:
            self._log(f"certificate error: {e}")
            return

        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(str(crt), str(key))

        self._thread = threading.Thread(
            target=self._run_loop,
            args=(ctx, lan),
            name="NodeFlowStreamServer",
            daemon=True,
        )
        self._thread.start()

    def _run_loop(self, ctx: ssl.SSLContext, lan: str) -> None:
        if _HAS_UVLOOP:
            loop = uvloop.new_event_loop()
        else:
            loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self._loop = loop
        self._active_protocol: NodeFlowProtocol | None = None

        async def runner() -> None:
            try:
                srv = await loop.create_server(
                    lambda: NodeFlowProtocol(self),
                    host="0.0.0.0",
                    port=self._port,
                    ssl=ctx,
                    reuse_address=True,
                )
            except OSError as e:
                self._log(f"could not bind TLS stream port {self._port}: {e}")
                return

            self._server = srv
            self._log(
                f"TLS stream server on 0.0.0.0:{self._port} — connect from phone to "
                f"{lan}:{self._port} (trust self-signed cert on mobile)"
            )
            async with srv:
                self.ready.set()
                try:
                    await self._wait_stop()
                finally:
                    self.ready.clear()

        try:
            loop.run_until_complete(runner())
        except Exception as e:
            self._log(f"stream server loop error: {e}")
        finally:
            pending = asyncio.all_tasks(loop)
            for t in pending:
                t.cancel()
            try:
                loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            except Exception:
                pass
            loop.close()
            self._loop = None
            self._server = None
            self._active_protocol = None
            self._log("TLS stream server stopped")

    async def _wait_stop(self) -> None:
        while not self._stop_evt.is_set():
            await asyncio.sleep(0.25)
        # Send graceful shutdown to active client before closing
        await self._notify_active_client_shutdown()
        if self._server:
            self._server.close()
            await self._server.wait_closed()

    async def _notify_active_client_shutdown(self) -> None:
        if self._active_protocol and self._active_protocol.transport:
            try:
                self._active_protocol.transport.write(_build_shutdown_frame())
            except Exception:
                pass

    # ── Multi-client handling ────────────────────────────────────────────

    def _register_protocol(self, protocol: NodeFlowProtocol) -> None:
        if self._active_protocol and self._active_protocol is not protocol:
            self._log(f"new client {protocol.peer} — disconnecting previous session")
            try:
                self._active_protocol.send_error(ERR_RATE_LIMITED, "replaced by new connection")
                self._active_protocol.transport.close()
            except Exception:
                pass
        self._active_protocol = protocol

    def _unregister_protocol(self, protocol: NodeFlowProtocol) -> None:
        if self._active_protocol is protocol:
            self._active_protocol = None

    def _dispatch(self, msg_type: int, flags: int, payload: memoryview) -> None:
        """Route a decoded frame to the appropriate callback with optimization."""
        if msg_type == MSG_VIDEO_JPEG:
            # Frame processing: skip frames if CPU lag > 100ms, buffer with circular buffer
            frame_start = time.monotonic()
            
            # Try to queue frame (may be skipped due to CPU lag)
            jpeg_bytes = bytes(payload)
            width = 640  # Default 480p
            height = 480
            
            if self._frame_processor.queue_frame(jpeg_bytes, width, height):
                # Get the frame from processor (respects frame rate throttling)
                next_frame = self._frame_processor.get_next_frame()
                if next_frame:
                    frame_data, metadata = next_frame
                    processing_time = (time.monotonic() - frame_start) * 1000  # ms
                    self._frame_processor.set_cpu_lag_ms(processing_time)
                    
                    # Record metrics
                    self._metrics.record_frame(len(frame_data), processing_time)
                    self._metrics.set_buffer_util(
                        self._frame_processor.get_buffer_utilization(),
                        self._frame_processor.get_buffer_utilization()
                    )
                    
                    # Dispatch to UI
                    self._on_video(frame_data)
            
            # Check if we should report metrics
            if self._metrics.should_report():
                snapshot = self._metrics.get_snapshot()
                metrics_msg = (
                    f"[STREAM] {snapshot.fps:.1f} FPS | "
                    f"{snapshot.bitrate_mbps:.2f} Mbps | "
                    f"Lag: {snapshot.cpu_lag_ms:.1f}ms | "
                    f"Drops: {snapshot.frame_drops} | "
                    f"Buffer: {snapshot.buffer_util_pct:.0f}%"
                )
                self._on_metrics(metrics_msg)
                self._log(metrics_msg)
                
        elif msg_type == MSG_AUDIO_F32:
            # Audio with jitter buffer and PTS synchronization
            channels = max(1, flags & 0x0F)
            if len(payload) % (4 * channels) != 0:
                return
            
            # Convert F32 to PCM16 mono (simple downmix if multi-channel)
            import struct as struct_module
            pcm16_bytes = self._f32_to_pcm16_mono(bytes(payload), channels)
            
            if pcm16_bytes:
                # Push into jitter buffer with PTS
                self._audio_jitter.push_chunk(pcm16_bytes, self._audio_chunk_index)
                self._audio_chunk_index += 1
                
                # Try to pop ready chunks
                while True:
                    chunk = self._audio_jitter.pop_chunk()
                    if chunk is None:
                        break
                    self._on_audio(chunk, 1)
                
                # Record metrics
                jitter_depth = self._audio_jitter.get_buffer_depth_ms()
                self._metrics.record_audio_chunk(len(pcm16_bytes), jitter_depth)
                
        elif msg_type == MSG_QUALITY_SET:
            quality = payload.tobytes().decode("utf-8", errors="replace")
            self._log(f"mobile requested quality change: {quality}")
            # Store quality for frame processing
            self._current_quality = quality.upper()
            self._log(f"Quality set to: {self._current_quality}")
            # Adjust frame processing based on quality
            if self._current_quality == "LOW":
                self._target_fps = 15  # Lower FPS for low quality
                self._log("Quality LOW: Target FPS set to 15")
            elif self._current_quality == "MED":
                self._target_fps = 30  # Balanced FPS
                self._log("Quality MED: Target FPS set to 30")
            elif self._current_quality == "HIGH":
                self._target_fps = 30  # High quality, maintain FPS
                self._log("Quality HIGH: Target FPS set to 30")
        elif msg_type == MSG_AUDIO_MUTE:
            is_muted = flags != 0
            self._log(f"mobile audio muted: {is_muted}")
        elif msg_type == MSG_VIDEO_TOGGLE:
            is_video_on = flags != 0
            self._log(f"mobile video toggled: {is_video_on}")
        elif msg_type in (MSG_QUALITY_SET, MSG_AUDIO_MUTE, MSG_VIDEO_TOGGLE):
            if self._on_control_msg:
                self._on_control_msg(msg_type, bytes(payload))

    def _f32_to_pcm16_mono(self, f32_bytes: bytes, channels: int) -> bytes:
        """
        Convert 32-bit float audio to 16-bit signed PCM mono.
        Downmixes multi-channel to mono (simple average).
        """
        import struct as struct_module
        
        if len(f32_bytes) % 4 != 0:
            return b""
        
        num_frames = len(f32_bytes) // (4 * channels)
        pcm16 = []
        
        for frame_idx in range(num_frames):
            # Average all channels
            sample_sum = 0.0
            for ch in range(channels):
                offset = (frame_idx * channels + ch) * 4
                (f32_val,) = struct_module.unpack_from("!f", f32_bytes, offset)
                sample_sum += f32_val
            
            avg_sample = sample_sum / channels
            
            # Clip to [-1.0, 1.0] and convert to int16
            clipped = max(-1.0, min(1.0, avg_sample))
            int16_val = int(clipped * 32767)
            pcm16.append(int16_val & 0xFFFF)
        
        return struct_module.pack(f"<{len(pcm16)}h", *pcm16)

    def stop(self) -> None:
        """Signal the server to shut down and wait for the thread to exit."""
        self._stop_evt.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=8.0)
        self.ready.clear()
        self._thread = None


class NodeFlowProtocol(asyncio.Protocol):
    def __init__(self, server: StreamServer):
        self.server = server
        self.transport: asyncio.Transport | None = None
        self.buf = bytearray()
        self.paired = False
        self.peer = ""

    def connection_made(self, transport: asyncio.Transport):
        self.transport = transport
        self.peer = str(transport.get_extra_info("peername"))
        sock = transport.get_extra_info("socket")
        if sock:
            try:
                # Transmission optimization: Tune TCP buffers for LAN streaming
                # 128KB each = ~260KB total per socket (good balance for E7500)
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 128 * 1024)  # Receive buffer
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 128 * 1024)  # Send buffer
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)  # Disable Nagle
            except OSError:
                pass
        self.server._log(f"stream client connected: {self.peer}")
        self.server._register_protocol(self)

    def data_received(self, data: bytes):
        self.buf.extend(data)
        while len(self.buf) >= HEADER_SIZE:
            magic, ver, msg_type, flags, payload_len = HEADER_STRUCT.unpack_from(self.buf, 0)
            if magic != MAGIC:
                self.server._log(f"bad magic from {self.peer}")
                self.transport.close()
                return
            if ver != STREAM_VERSION:
                self.send_error(ERR_BAD_VERSION, f"expected v{STREAM_VERSION}, got v{ver}")
                self.transport.close()
                return
            if payload_len > MAX_PAYLOAD_SIZE:
                self.send_error(ERR_PAYLOAD_TOO_LARGE, "payload too large")
                self.transport.close()
                return
            frame_total = HEADER_SIZE + payload_len
            if len(self.buf) < frame_total:
                break
            
            payload = memoryview(self.buf)[HEADER_SIZE:frame_total]
            
            if not self.paired:
                if msg_type == MSG_PAIR_REQUEST:
                    try:
                        code = bytes(payload).decode("utf-8")
                        if code == self.server._pairing_code:
                            self.paired = True
                            self.transport.write(_build_server_frame(MSG_PAIR_ACCEPT, 0, b""))
                            self.server._log(f"client {self.peer} paired successfully")
                            if self.server._on_client_paired:
                                self.server._on_client_paired()
                        else:
                            self.server._log(f"invalid pairing code from {self.peer}")
                            self.send_error(ERR_INVALID_PAIRING, "invalid code")
                            self.transport.close()
                            return
                    except Exception:
                        pass
                else:
                    self.server._log(f"client {self.peer} must send PAIR_REQUEST first")
                    self.transport.close()
                    return
            else:
                self.server._dispatch(msg_type, flags, payload)
                
            del self.buf[:frame_total]

    def connection_lost(self, exc):
        self.server._log(f"stream client disconnected: {self.peer}")
        self.server._unregister_protocol(self)

    def send_error(self, code: int, msg: str):
        if self.transport:
            self.transport.write(_build_error_frame(code, msg))
