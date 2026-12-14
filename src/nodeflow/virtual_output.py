"""Phase 2 outputs: feed the decoded stream into a virtual camera and VB-Cable mic.

Both feeds are optional and self-disable with one log line when the backend
drivers (OBS Virtual Camera, VB-Cable) or Python deps (numpy, pyvirtualcam,
sounddevice) are missing, so the app keeps working without them.
"""

from __future__ import annotations

import io
import queue
import threading
from collections.abc import Callable

LogFn = Callable[[str], None]

_SAMPLE_RATE = 48000
_CAM_FPS = 15
_MAX_CAM_QUEUE = 2   # frames; drop stale rather than grow latency
_MAX_MIC_QUEUE = 10  # ~200 ms of 20 ms PCM chunks


class _VirtualCameraFeed:
    """JPEG bytes -> pyvirtualcam 'OBS Virtual Camera' (appears as a webcam)."""

    def __init__(self, log_fn: LogFn) -> None:
        self._log = log_fn
        self._q: queue.Queue[bytes] = queue.Queue(maxsize=_MAX_CAM_QUEUE)
        self._stop = threading.Event()
        self._disabled = False
        self._thread = threading.Thread(target=self._run, name="NodeFlowVirtualCam", daemon=True)
        self._thread.start()

    def push(self, jpeg: bytes) -> None:
        if self._disabled or not jpeg:
            return
        try:
            self._q.put_nowait(jpeg)
        except queue.Full:
            try:
                self._q.get_nowait()
            except queue.Empty:
                pass
            try:
                self._q.put_nowait(jpeg)
            except queue.Full:
                pass

    def _fail(self, reason: str) -> None:
        self._disabled = True
        self._log(f"[VIRTUAL-CAM] disabled: {reason}")

    def _run(self) -> None:
        try:
            import numpy as np
            import pyvirtualcam
            from PIL import Image
        except Exception as exc:
            self._fail(f"deps unavailable ({exc})")
            return

        cam = None
        while not self._stop.is_set():
            try:
                jpeg = self._q.get(timeout=0.5)
            except queue.Empty:
                continue
            try:
                img = Image.open(io.BytesIO(jpeg)).convert("RGB")
                # Match the preview rotation (phone frames arrive landscape).
                img = img.rotate(-90, expand=True)
                frame = np.asarray(img)
                h, w = frame.shape[:2]
                if cam is None or cam.size != (w, h):
                    if cam is not None:
                        cam.close()
                    cam = pyvirtualcam.Camera(w, h, _CAM_FPS, fmt=pyvirtualcam.PixelFormat.RGB)
                    self._log(f"[VIRTUAL-CAM] streaming {w}x{h}@{_CAM_FPS} via {cam.backend}")
                cam.send(frame)
                cam.sleep_until_next_frame()
            except Exception as exc:
                self._fail(f"{exc}")
                return
        if cam is not None:
            try:
                cam.close()
            except Exception:
                pass

    def close(self) -> None:
        self._stop.set()
        self._thread.join(timeout=2.0)


class _VirtualMicFeed:
    """PCM16 mono 48 kHz -> VB-Cable 'CABLE Input' (record as 'CABLE Output')."""

    def __init__(self, log_fn: LogFn) -> None:
        self._log = log_fn
        self._q: queue.Queue[bytes] = queue.Queue(maxsize=_MAX_MIC_QUEUE)
        self._stop = threading.Event()
        self._disabled = False
        self._thread = threading.Thread(target=self._run, name="NodeFlowVirtualMic", daemon=True)
        self._thread.start()

    def push(self, pcm16_le: bytes) -> None:
        if self._disabled or not pcm16_le:
            return
        try:
            self._q.put_nowait(pcm16_le)
        except queue.Full:
            try:
                self._q.get_nowait()
            except queue.Empty:
                pass
            try:
                self._q.put_nowait(pcm16_le)
            except queue.Full:
                pass

    def _fail(self, reason: str) -> None:
        self._disabled = True
        self._log(f"[VIRTUAL-MIC] disabled: {reason}")

    def _run(self) -> None:
        try:
            import numpy as np
            import sounddevice as sd
        except Exception as exc:
            self._fail(f"deps unavailable ({exc})")
            return

        try:
            devices = sd.query_devices()
            out_idx = next(
                (i for i, d in enumerate(devices)
                 if d["max_output_channels"] > 0 and "cable input" in d["name"].lower()),
                None,
            )
            if out_idx is None:
                self._fail("VB-Cable not found (install VB-CABLE)")
                return
            stream = sd.OutputStream(
                device=out_idx,
                samplerate=_SAMPLE_RATE,
                channels=1,
                dtype="int16",
            )
            stream.start()
        except Exception as exc:
            self._fail(f"{exc}")
            return
        self._log(f"[VIRTUAL-MIC] streaming to {devices[out_idx]['name']}")

        while not self._stop.is_set():
            try:
                pcm = self._q.get(timeout=0.5)
            except queue.Empty:
                continue
            try:
                stream.write(np.frombuffer(pcm, dtype=np.int16))
            except Exception as exc:
                self._fail(f"{exc}")
                try:
                    stream.close()
                except Exception:
                    pass
                return
        try:
            stream.stop()
            stream.close()
        except Exception:
            pass

    def close(self) -> None:
        self._stop.set()
        self._thread.join(timeout=2.0)


class VirtualOutputs:
    """Owns both Phase 2 feeds; safe to call when drivers are absent."""

    def __init__(self, log_fn: LogFn) -> None:
        self._cam = _VirtualCameraFeed(log_fn)
        self._mic = _VirtualMicFeed(log_fn)

    def push_frame(self, jpeg: bytes) -> None:
        self._cam.push(jpeg)

    def push_pcm(self, pcm16_le: bytes) -> None:
        self._mic.push(pcm16_le)

    def close(self) -> None:
        self._cam.close()
        self._mic.close()
