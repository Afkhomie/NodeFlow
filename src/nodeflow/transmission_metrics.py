"""
Lightweight streaming metrics tracker for FPS, bitrate, and buffer health.
Designed for "Relic-Class" hardware (Intel E7500 + GMA 4500).
"""

from __future__ import annotations

import time
from collections import deque
from typing import NamedTuple


class StreamMetrics(NamedTuple):
    """Snapshot of current streaming health."""

    fps: float  # Frames per second (video only)
    bitrate_mbps: float  # Megabits per second
    frame_drops: int  # Cumulative frames skipped due to lag
    buffer_util_pct: float  # Circular buffer utilization (0-100%)
    cpu_lag_ms: float  # Time taken to process last frame
    audio_jitter_ms: float  # Jitter buffer depth (milliseconds)


class TransmissionMetrics:
    """
    Thread-safe streaming metrics tracker.
    
    Tracks frame rate, bitrate, buffer depth, CPU lag, and jitter.
    Reports aggregated stats every 5 seconds.
    """

    def __init__(self, report_interval: float = 5.0) -> None:
        """
        Args:
            report_interval: Seconds between metric aggregation (default 5.0).
        """
        self._report_interval = report_interval
        self._last_report_time = time.monotonic()

        # Video metrics
        self._frame_times = deque(maxlen=300)  # Keep last ~300 frames for FPS calc
        self._last_frame_time: float | None = None
        self._frame_drops = 0
        self._total_video_bytes = 0

        # Audio metrics
        self._audio_jitter_depths = deque(maxlen=100)
        self._total_audio_bytes = 0

        # Buffer health
        self._buffer_peak_util = 0.0
        self._buffer_current_util = 0.0

        # CPU lag tracking
        self._cpu_lag_times = deque(maxlen=60)  # Track last 60 frame processing times

    def record_frame(self, jpeg_bytes: int, processing_time_ms: float) -> None:
        """
        Record a video frame reception and processing time.
        
        Args:
            jpeg_bytes: Size of JPEG frame in bytes.
            processing_time_ms: Time spent processing this frame (milliseconds).
        """
        now = time.monotonic()
        self._total_video_bytes += jpeg_bytes

        # Track frame timing for FPS calculation
        if self._last_frame_time is not None:
            frame_interval = now - self._last_frame_time
            self._frame_times.append(frame_interval)

        self._last_frame_time = now
        self._cpu_lag_times.append(processing_time_ms)

    def record_frame_drop(self, count: int = 1) -> None:
        """Record skipped frames due to CPU lag."""
        self._frame_drops += count

    def record_audio_chunk(self, pcm_bytes: int, jitter_depth_ms: float) -> None:
        """
        Record an audio chunk and current jitter buffer depth.
        
        Args:
            pcm_bytes: Size of PCM audio chunk in bytes.
            jitter_depth_ms: Current jitter buffer depth in milliseconds.
        """
        self._total_audio_bytes += pcm_bytes
        self._audio_jitter_depths.append(jitter_depth_ms)

    def set_buffer_util(self, current_pct: float, peak_pct: float) -> None:
        """
        Update circular buffer utilization metrics.
        
        Args:
            current_pct: Current buffer utilization (0-100%).
            peak_pct: Peak utilization since last report.
        """
        self._buffer_current_util = min(100.0, max(0.0, current_pct))
        self._buffer_peak_util = max(self._buffer_peak_util, peak_pct)

    def get_snapshot(self) -> StreamMetrics:
        """
        Get current metrics snapshot without resetting counters.
        Returns aggregated values over the collection window.
        """
        # Calculate FPS from frame intervals
        fps = 0.0
        if len(self._frame_times) >= 2:
            avg_interval = sum(self._frame_times) / len(self._frame_times)
            if avg_interval > 0:
                fps = 1.0 / avg_interval
        
        # Calculate bitrate (bytes/sec → Mbps)
        elapsed = time.monotonic() - self._last_report_time
        bitrate_mbps = 0.0
        if elapsed > 0:
            total_bits = (self._total_video_bytes + self._total_audio_bytes) * 8
            bitrate_mbps = (total_bits / elapsed) / 1_000_000
        
        # Average CPU lag
        cpu_lag_ms = (
            sum(self._cpu_lag_times) / len(self._cpu_lag_times)
            if self._cpu_lag_times
            else 0.0
        )
        
        # Average jitter
        audio_jitter_ms = (
            sum(self._audio_jitter_depths) / len(self._audio_jitter_depths)
            if self._audio_jitter_depths
            else 0.0
        )

        return StreamMetrics(
            fps=fps,
            bitrate_mbps=bitrate_mbps,
            frame_drops=self._frame_drops,
            buffer_util_pct=self._buffer_current_util,
            cpu_lag_ms=cpu_lag_ms,
            audio_jitter_ms=audio_jitter_ms,
        )

    def should_report(self) -> bool:
        """Check if it's time to report metrics (based on report_interval)."""
        now = time.monotonic()
        if now - self._last_report_time >= self._report_interval:
            self._last_report_time = now
            # Reset byte counters after reporting
            self._total_video_bytes = 0
            self._total_audio_bytes = 0
            self._buffer_peak_util = 0.0
            return True
        return False

    def reset(self) -> None:
        """Reset all metrics (called on new connection)."""
        self._frame_times.clear()
        self._last_frame_time = None
        self._frame_drops = 0
        self._total_video_bytes = 0
        self._total_audio_bytes = 0
        self._audio_jitter_depths.clear()
        self._cpu_lag_times.clear()
        self._buffer_peak_util = 0.0
        self._buffer_current_util = 0.0
        self._last_report_time = time.monotonic()
