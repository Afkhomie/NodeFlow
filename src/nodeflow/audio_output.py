"""44.1 kHz mono PCM16 playback via Qt Multimedia (no NumPy / sounddevice)."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable

from PyQt6.QtCore import QByteArray, QObject, QTimer
from PyQt6.QtMultimedia import QAudioFormat, QAudioSink, QMediaDevices

LogFn = Callable[[str], None]

SAMPLE_RATE = 48000
_BYTES_PER_FRAME_MONO = 2  # int16 mono

# ~0.35 s max queued PCM before dropping oldest (smooth mobile jitter).
# Must stay above _PREBUFFER_BYTES or playback can never start.
_MAX_QUEUED_BYTES = int(SAMPLE_RATE * _BYTES_PER_FRAME_MONO * 0.35)

# Prebuffer before draining to the sink: absorbs network jitter and sets the
# A/V sync offset (video is delayed by the same amount on the GUI side).
_PREBUFFER_BYTES = SAMPLE_RATE * _BYTES_PER_FRAME_MONO // 5  # 200 ms


class AudioPlayback44100(QObject):
    """Consumes mono PCM16 samples at 44.1 kHz (little-endian)."""

    def __init__(self, log_fn: LogFn, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._log = log_fn
        self._ring: deque[bytes] = deque()
        self._pending_byte_len = 0
        self._sink: QAudioSink | None = None
        self._io = None
        self._started = False
        self._open_failed = False
        self._primed = False
        self._drain_err_logged = False  # prebuffer satisfied at least once

        self._timer = QTimer(self)
        self._timer.setInterval(10)
        self._timer.timeout.connect(self._drain)

    def push_pcm16_mono_bytes(self, pcm16_le: bytes) -> None:
        """Little-endian signed 16-bit mono PCM."""
        if not pcm16_le:
            return
        self._push_pcm_bytes(pcm16_le)

    def _push_pcm_bytes(self, pcm16_le: bytes) -> None:
        if len(pcm16_le) % _BYTES_PER_FRAME_MONO != 0:
            return
        if not self._started and not self._open_failed:
            self._open_sink()
        if not self._started:
            return
        self._ring.append(pcm16_le)
        self._pending_byte_len += len(pcm16_le)
        while self._pending_byte_len > _MAX_QUEUED_BYTES and len(self._ring) > 1:
            dropped = self._ring.popleft()
            self._pending_byte_len -= len(dropped)
        if not self._timer.isActive() and self._io is not None and (self._primed or self._pending_byte_len >= _PREBUFFER_BYTES):
            self._primed = True
            self._timer.start()

    def _open_sink(self) -> None:
        if self._started or self._open_failed:
            return
        device = QMediaDevices.defaultAudioOutput()
        if device is None:
            self._log("no default audio output device")
            self._open_failed = True
            return

        fmt = QAudioFormat()
        fmt.setSampleRate(SAMPLE_RATE)
        fmt.setChannelCount(1)
        fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)

        if not device.isFormatSupported(fmt):
            self._log(f"44.1 kHz mono pcm16 not supported by {device.description()}")
            self._open_failed = True
            return

        try:
            self._sink = QAudioSink(device, fmt, self)
            self._io = self._sink.start()
            self._started = True
            self._log(f"audio output started: {device.description()} {SAMPLE_RATE}Hz mono")
        except Exception as e:
            self._log(f"audio output failed ({SAMPLE_RATE} Hz): {e}")

    def _drain(self) -> None:
        if self._io is None:
            return
        chunk_budget = 8192
        written = 0
        while written < chunk_budget and self._ring:
            block = self._ring[0]
            take = min(len(block), chunk_budget - written)
            chunk = QByteArray(block[:take])
            n = self._io.write(chunk)
            if n <= 0:
                if not self._drain_err_logged:
                    self._drain_err_logged = True
                    err = self._sink.error() if self._sink else "no sink"
                    self._log(f"audio drain write failed: n={n} state={self._sink.state() if self._sink else '?'} error={err}")
                break
            written += n
            if n >= len(block):
                self._ring.popleft()
                self._pending_byte_len -= len(block)
            else:
                self._ring[0] = block[n:]
                self._pending_byte_len -= n

        if not self._ring:
            self._timer.stop()

    def stop(self) -> None:
        self._timer.stop()
        self._ring.clear()
        self._pending_byte_len = 0
        if self._sink is not None:
            try:
                self._sink.stop()
            except Exception:
                pass
            self._sink = None
        self._io = None
        self._started = False
        self._open_failed = False
        self._primed = False
        self._drain_err_logged = False
