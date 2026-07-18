"""
Audio jitter buffer with PTS (Presentation Time Stamp) synchronization.

Designed for low-bandwidth LAN streaming with variable latency.
Prevents audio crackling by buffering small jitter variations.
"""

from __future__ import annotations

import struct
import time
from collections import deque
from typing import NamedTuple


class AudioChunk(NamedTuple):
    """Audio chunk with presentation timestamp."""

    timestamp_ms: float  # When this chunk should be played
    pcm_bytes: bytes  # Raw PCM16 mono audio
    size_samples: int  # Number of samples (for duration calc)


class AudioJitterBuffer:
    """
    Jitter buffer for 44.1 kHz mono PCM16 audio.
    
    Features:
    - Absorbs network jitter (up to ~350ms buffer depth)
    - Basic PTS (Presentation Time Stamp) synchronization
    - Smooth playback on network with variable latency
    - Prevents "crackling" from underruns
    
    Constraints (Relic-Class):
    - No heavy resampling or DSP
    - Simple deque-based FIFO buffer
    - Max ~15KB buffered (~350ms at 44.1 kHz mono)
    """

    SAMPLE_RATE = 44100
    BYTES_PER_SAMPLE = 2  # 16-bit mono

    # Buffer depth: 0.35 seconds (prevents jitter without excessive latency)
    TARGET_BUFFER_DEPTH_MS = 350.0
    MAX_BUFFER_BYTES = int((SAMPLE_RATE * BYTES_PER_SAMPLE * TARGET_BUFFER_DEPTH_MS) / 1000)

    def __init__(self) -> None:
        """Initialize jitter buffer."""
        self._buffer: deque[AudioChunk] = deque()
        self._current_playback_time_ms = 0.0
        self._start_time = time.monotonic()
        self._pts_initialized = False
        self._total_samples_delivered = 0
        self._underruns = 0

    def push_chunk(self, pcm_bytes: bytes, chunk_index: int) -> None:
        """
        Push incoming audio chunk into buffer.
        
        Calculates PTS based on chunk index and sample rate.
        Implements basic PTS synchronization by checking against playback progress.
        
        Args:
            pcm_bytes: Raw PCM16 mono audio bytes (little-endian).
            chunk_index: Sequence number of this chunk (0, 1, 2, ...).
        """
        if not pcm_bytes or len(pcm_bytes) % self.BYTES_PER_SAMPLE != 0:
            return

        # Calculate how many samples this chunk contains
        num_samples = len(pcm_bytes) // self.BYTES_PER_SAMPLE

        # Calculate PTS: chunk_index * samples_per_chunk / sample_rate * 1000 ms
        # Assuming chunks arrive in order with consistent sample count
        pts_ms = (chunk_index * num_samples / self.SAMPLE_RATE) * 1000.0

        # Initialize playback tracking on first chunk
        if not self._pts_initialized:
            self._current_playback_time_ms = pts_ms
            self._pts_initialized = True

        chunk = AudioChunk(
            timestamp_ms=pts_ms,
            pcm_bytes=pcm_bytes,
            size_samples=num_samples,
        )

        self._buffer.append(chunk)

        # Enforce max buffer depth (discard oldest if exceeded)
        current_depth_bytes = sum(c.pcm_bytes.__len__() for c in self._buffer)
        while current_depth_bytes > self.MAX_BUFFER_BYTES and len(self._buffer) > 1:
            discarded = self._buffer.popleft()
            current_depth_bytes -= len(discarded.pcm_bytes)

    def pop_chunk(self) -> bytes | None:
        """
        Pop next audio chunk ready for playback.
        
        Checks PTS to ensure chunk is at or past current playback time.
        Prevents early playback that causes audio artifacts.
        
        Returns:
            PCM16 bytes if a chunk is ready, None if buffer underrun.
        """
        if not self._buffer:
            self._underruns += 1
            return None

        chunk = self._buffer[0]

        # If chunk's PTS is still in the future, don't play it yet
        if chunk.timestamp_ms > self._current_playback_time_ms + 100:  # Allow 100ms slack
            return None

        # Pop and update playback time
        self._buffer.popleft()
        chunk_duration_ms = (chunk.size_samples / self.SAMPLE_RATE) * 1000.0
        self._current_playback_time_ms += chunk_duration_ms
        self._total_samples_delivered += chunk.size_samples

        return chunk.pcm_bytes

    def get_buffer_depth_ms(self) -> float:
        """
        Get current jitter buffer depth in milliseconds.
        
        Returns approximate time of audio queued in buffer.
        """
        if not self._buffer:
            return 0.0

        total_samples = sum(c.size_samples for c in self._buffer)
        return (total_samples / self.SAMPLE_RATE) * 1000.0

    def reset(self) -> None:
        """Reset buffer (called on new connection)."""
        self._buffer.clear()
        self._current_playback_time_ms = 0.0
        self._pts_initialized = False
        self._total_samples_delivered = 0
        self._underruns = 0
        self._start_time = time.monotonic()

    @property
    def is_buffer_healthy(self) -> bool:
        """
        Check if buffer depth is healthy (not too shallow, not too deep).
        
        Healthy range: 50-350ms. Below 50ms risks underruns; above 350ms adds latency.
        """
        depth = self.get_buffer_depth_ms()
        return 50.0 <= depth <= self.TARGET_BUFFER_DEPTH_MS

    @property
    def underrun_count(self) -> int:
        """Total number of times buffer had no data when pop_chunk() was called."""
        return self._underruns
