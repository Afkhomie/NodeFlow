"""
Frame processing manager for low-end hardware (E7500 + GMA 4500).

Handles:
- Frame skipping if CPU lag exceeds 100ms
- Circular buffer to prevent memory ballooning
- Resolution scaling (480p / 720p)
- Frame rate throttling
"""

from __future__ import annotations

import time
from collections import deque
from enum import Enum
from typing import NamedTuple


class Resolution(Enum):
    """Supported video resolutions for streaming."""

    RES_480P = (640, 480)  # Default for older hardware
    RES_720P = (1280, 720)  # Higher quality, more CPU intensive


class FrameMetadata(NamedTuple):
    """Metadata for a queued video frame."""

    timestamp: float  # When frame was queued
    size_bytes: int  # JPEG size in bytes
    width: int
    height: int


class FrameProcessor:
    """
    Manages video frame reception, buffering, and skipping for low-end hardware.
    
    Features:
    - Automatic frame skipping if processing lag > 100ms
    - Circular buffer to cap memory usage
    - Resolution tracking for adaptive quality
    - Processes one frame every ~33ms (30 FPS target for E7500)
    """

    # CPU lag threshold: if > 100ms, skip frames
    CPU_LAG_THRESHOLD_MS = 100.0

    # Default frame buffer size (small to prevent memory bloat)
    MAX_BUFFERED_FRAMES = 12

    # Target frame time for smooth playback on E7500 (~30 FPS = 33.3ms per frame)
    TARGET_FRAME_TIME_MS = 33.3

    def __init__(self, max_buffer_frames: int = MAX_BUFFERED_FRAMES) -> None:
        """
        Args:
            max_buffer_frames: Maximum frames to hold in buffer (older frames dropped if exceeded).
        """
        self._buffer: deque[tuple[bytes, FrameMetadata]] = deque(maxlen=max_buffer_frames)
        self._last_process_time = time.monotonic()
        self._cpu_lag_ms = 0.0
        self._frames_skipped = 0
        self._resolution = Resolution.RES_480P
        self._should_skip_next = False
        self._last_frame_process_time = time.monotonic()

    def queue_frame(self, jpeg_data: bytes, width: int, height: int) -> bool:
        """
        Queue a video frame for processing.
        
        If buffer is full, drops oldest frame (circular buffer behavior).
        Updates resolution based on frame dimensions.
        
        Args:
            jpeg_data: JPEG-encoded video frame bytes.
            width: Frame width in pixels.
            height: Frame height in pixels.
            
        Returns:
            True if frame was queued, False if should be skipped.
        """
        now = time.monotonic()
        
        # Detect if we should skip this frame due to CPU lag
        time_since_last = (now - self._last_frame_process_time) * 1000
        if time_since_last < self.TARGET_FRAME_TIME_MS and self._cpu_lag_ms > self.CPU_LAG_THRESHOLD_MS:
            self._frames_skipped += 1
            return False

        # Update resolution
        self._detect_resolution(width, height)
        
        # Add to buffer (oldest drops automatically if full)
        metadata = FrameMetadata(
            timestamp=now,
            size_bytes=len(jpeg_data),
            width=width,
            height=height,
        )
        self._buffer.append((jpeg_data, metadata))
        
        self._last_frame_process_time = now
        return True

    def get_next_frame(self) -> tuple[bytes, FrameMetadata] | None:
        """
        Retrieve next queued frame if ready.
        
        Enforces target frame time to smooth out jitter and reduce CPU load.
        
        Returns:
            (jpeg_bytes, metadata) or None if no frame ready yet.
        """
        now = time.monotonic()
        time_since_process = (now - self._last_process_time) * 1000
        
        # Don't process faster than target frame time
        if time_since_process < self.TARGET_FRAME_TIME_MS:
            return None
        
        if not self._buffer:
            return None
        
        frame_data, metadata = self._buffer.popleft()
        
        # Update processing lag
        self._cpu_lag_ms = time_since_process
        self._last_process_time = now
        
        return (frame_data, metadata)

    def set_cpu_lag_ms(self, lag_ms: float) -> None:
        """
        Update measured CPU lag from frame processing.
        
        Used to decide if next frame should be skipped.
        """
        self._cpu_lag_ms = max(0.0, lag_ms)

    def get_buffer_utilization(self) -> float:
        """
        Get current buffer utilization as percentage (0-100%).
        """
        return (len(self._buffer) / self._buffer.maxlen) * 100.0 if self._buffer.maxlen > 0 else 0.0

    def _detect_resolution(self, width: int, height: int) -> None:
        """Detect and track resolution from incoming frame."""
        if width >= 1280 and height >= 720:
            self._resolution = Resolution.RES_720P
        else:
            self._resolution = Resolution.RES_480P

    @property
    def current_resolution(self) -> Resolution:
        """Current detected resolution."""
        return self._resolution

    @property
    def frames_skipped(self) -> int:
        """Total frames skipped due to CPU lag."""
        return self._frames_skipped

    @property
    def buffered_frame_count(self) -> int:
        """Current number of frames in buffer."""
        return len(self._buffer)

    def reset(self) -> None:
        """Reset all counters (called on new connection)."""
        self._buffer.clear()
        self._frames_skipped = 0
        self._cpu_lag_ms = 0.0
        self._last_process_time = time.monotonic()
        self._last_frame_process_time = time.monotonic()
