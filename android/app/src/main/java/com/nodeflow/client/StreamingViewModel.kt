package com.nodeflow.client

import android.app.Application
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.util.Log
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.LiveData
import androidx.lifecycle.MutableLiveData
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlinx.coroutines.delay
import java.io.IOException

/**
 * StreamingViewModel: Modern reactive state management for NodeFlow.
 *
 * This ViewModel survives screen rotation and separates UI concerns from business logic.
 * Uses Kotlin StateFlow for reactive updates (no more manual observeForever calls).
 *
 * Key Benefits:
 * - Screen rotation safe: State is retained
 * - Memory leak free: No anonymous listeners
 * - Thread-safe: All updates on Main dispatcher
 * - Composable: Easy to test and reason about
 */
class StreamingViewModel(application: Application) : AndroidViewModel(application) {

    private val tag = "NodeFlowVM"

    // The actual mutable state (private to this ViewModel)
    private val _uiState = MutableStateFlow(UIState())
    // Expose as read-only StateFlow to UI
    val uiState: StateFlow<UIState> = _uiState.asStateFlow()
    
    // LiveData wrapper for Java interop (MainActivity can observe this)
    @JvmField
    val uiStateLiveData = MutableLiveData<UIState>()
    
    // Update LiveData when StateFlow changes
    init {
        viewModelScope.launch {
            uiState.collect { state ->
                uiStateLiveData.postValue(state)
            }
        }
    }

    // Controller instance (shared with MainActivity for now, can be moved to repository)
    private val controller = AppController()

    /**
     * StateFlow only emits when `value` is assigned a new instance — mutating
     * `_uiState.value.field` in place never reaches collectors. Always go
     * through this helper so UI observers actually fire.
     */
    private fun mutate(block: (UIState) -> Unit) {
        val cur = _uiState.value
        val next = UIState(
            connectionState = cur.connectionState,
            statusMessage = cur.statusMessage,
            isPaired = cur.isPaired,
            isStreaming = cur.isStreaming,
            audioEnabled = cur.audioEnabled,
            videoEnabled = cur.videoEnabled,
            currentQuality = cur.currentQuality,
            loudnessLevel = cur.loudnessLevel
        )
        block(next)
        _uiState.value = next
    }

    // Expose controller for MainActivity access (state checks, video frame sending)
    fun getController(): AppController = controller

    // Audio capture constants
    private val SAMPLE_RATE = 48000
    private val AUDIO_CHUNK_MS = 20
    private val AUDIO_CHUNK_BYTES = (SAMPLE_RATE * AUDIO_CHUNK_MS * 2) / 1000
    private val MIC_GAIN = 4 // digital boost; phone mics run quiet

    fun connect(host: String, port: Int, code: String) {
        // Already paired/streaming: a second connect() would hit ensureState(IDLE)
        // and its ERROR path would tear down the healthy socket. No-op instead.
        val st = controller.state
        if (st == AppController.State.PAIRED || st == AppController.State.STREAMING) {
            mutate {
                it.connectionState = ConnectionState.PAIRED
                it.statusMessage = "Already connected"
                it.isPaired = true
            }
            return
        }
        viewModelScope.launch(Dispatchers.IO) {
            try {
                mutate {
                    it.connectionState = ConnectionState.CONNECTING
                    it.statusMessage = "Connecting to $host:$port..."
                }

                // Call the Java controller (no changes needed to existing code)
                controller.connectAndPair(host, port, code)

                mutate {
                    it.connectionState = ConnectionState.PAIRED
                    it.statusMessage = "Paired successfully!"
                    it.isPaired = true
                }

                Log.d(tag, "Paired with server")
            } catch (e: Exception) {
                Log.e(tag, "Connection failed: ${e.message}", e)
                mutate {
                    it.connectionState = ConnectionState.ERROR
                    it.statusMessage = "Error: ${e.message}"
                    it.isPaired = false
                }
            }
        }
    }

    fun disconnect() {
        viewModelScope.launch(Dispatchers.IO) {
            try {
                controller.disconnect()
                mutate {
                    it.connectionState = ConnectionState.IDLE
                    it.statusMessage = "Disconnected"
                    it.isPaired = false
                    it.isStreaming = false
                }
                Log.d(tag, "Disconnected")
            } catch (e: Exception) {
                Log.e(tag, "Disconnect failed: ${e.message}")
            }
        }
    }

    fun stopStreaming() {
        viewModelScope.launch(Dispatchers.IO) {
            try {
                controller.stopStreamingMode()
                mutate {
                    it.isStreaming = false
                    it.statusMessage = "Streaming stopped"
                }
                Log.d(tag, "Streaming stopped")
            } catch (e: Exception) {
                Log.e(tag, "Stream stop failed: ${e.message}")
            }
        }
    }

    fun toggleAudio(enabled: Boolean) {
        viewModelScope.launch(Dispatchers.IO) {
            try {
                controller.sendAudioToggle(enabled)
                mutate { it.audioEnabled = enabled }
                Log.d(tag, "Audio toggled: $enabled")
            } catch (e: Exception) {
                Log.e(tag, "Audio toggle failed: ${e.message}")
            }
        }
    }

    fun toggleVideo(enabled: Boolean) {
        viewModelScope.launch(Dispatchers.IO) {
            try {
                controller.sendVideoToggle(enabled)
                mutate { it.videoEnabled = enabled }
                Log.d(tag, "Video toggled: $enabled")
            } catch (e: Exception) {
                Log.e(tag, "Video toggle failed: ${e.message}")
            }
        }
    }

    fun setQuality(quality: String) {
        viewModelScope.launch(Dispatchers.IO) {
            try {
                controller.setQuality(quality)
                mutate { it.currentQuality = quality }
                Log.d(tag, "Quality set to: $quality")
            } catch (e: Exception) {
                Log.e(tag, "Quality change failed: ${e.message}")
            }
        }
    }

    fun resetController() {
        controller.reset()
    }

    private val audioCaptureRunning = java.util.concurrent.atomic.AtomicBoolean(false)
    private val receiverRunning = java.util.concurrent.atomic.AtomicBoolean(false)

    fun startAudioCapture() {
        if (!audioCaptureRunning.compareAndSet(false, true)) return
        viewModelScope.launch(Dispatchers.IO) {
            val minBuf = AudioRecord.getMinBufferSize(SAMPLE_RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT)
            if (minBuf <= 0) {
                Log.e(tag, "AudioRecord buffer size unavailable: $minBuf")
                mutate { it.statusMessage = "Microphone unavailable" }
                return@launch
            }

            val recorder = AudioRecord(
                MediaRecorder.AudioSource.VOICE_COMMUNICATION,
                SAMPLE_RATE,
                AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_16BIT,
                maxOf(minBuf, AUDIO_CHUNK_BYTES * 2)
            )
            if (recorder.state != AudioRecord.STATE_INITIALIZED) {
                Log.e(tag, "AudioRecord init failed, state=${recorder.state}")
                mutate { it.statusMessage = "Microphone init failed" }
                recorder.release()
                return@launch
            }
            val buffer = ByteArray(AUDIO_CHUNK_BYTES)

            try {
                recorder.startRecording()
                if (recorder.recordingState != AudioRecord.RECORDSTATE_RECORDING) {
                    Log.e(tag, "AudioRecord start failed, state=${recorder.recordingState}")
                    mutate { it.statusMessage = "Microphone start failed" }
                    return@launch
                }
                Log.d(tag, "Audio capture started")

                var chunkTick = 0
                while (controller.isConnected()) {
                    val n = recorder.read(buffer, 0, buffer.size)
                    if (n > 0) {
                        // Round down to even (16-bit samples); n is already even in practice.
                        val pcmBytes = n and -2
                        if (pcmBytes <= 0) continue

                        // Digital gain with int16 clipping, applied before loudness/send.
                        var gi = 0
                        while (gi < pcmBytes) {
                            var s = ((buffer[gi + 1].toInt() and 0xff) shl 8) or (buffer[gi].toInt() and 0xff)
                            if (s >= 0x8000) s -= 0x10000 // sign-extend int16
                            val v = (s * MIC_GAIN).coerceIn(-32768, 32767)
                            buffer[gi] = (v and 0xff).toByte()
                            buffer[gi + 1] = ((v shr 8) and 0xff).toByte()
                            gi += 2
                        }

                        // Loudness ~12 Hz is plenty for a meter; avoids 50 UI emissions/sec.
                        if (++chunkTick % 4 == 0) {
                            var sum = 0.0
                            for (i in 0 until pcmBytes step 2) {
                                var sample = ((buffer[i + 1].toInt() and 0xff) shl 8) or (buffer[i].toInt() and 0xff)
                                if (sample >= 0x8000) sample -= 0x10000
                                sum += sample * sample
                            }
                            val amp = Math.sqrt(sum / (pcmBytes / 2)).toInt()
                            val level = minOf(100, amp / 300)
                            mutate { it.loudnessLevel = level }
                        }

                        if (_uiState.value.audioEnabled) {
                            try {
                                controller.onMessage(
                                    Protocol.Message(
                                        Protocol.TYPE_AUDIO_FRAME,
                                        Protocol.encodeBinaryPayload(buffer, 0, pcmBytes)
                                    )
                                )
                            } catch (e: Exception) {
                                if (chunkTick % 250 == 0) {
                                    Log.e(tag, "Audio send failed: ${e.message}")
                                }
                            }
                            val nowStreaming = controller.state == AppController.State.STREAMING
                            if (nowStreaming != _uiState.value.isStreaming) {
                                mutate { it.isStreaming = nowStreaming }
                            }
                        }
                    }
                }
            } catch (e: Exception) {
                Log.e(tag, "Audio capture error", e)
                mutate { it.statusMessage = "Audio capture failed: ${e.message}" }
            } finally {
                audioCaptureRunning.set(false)
                try {
                    recorder.stop()
                } catch (e: Exception) {
                    Log.e(tag, "Error stopping recorder", e)
                }
                recorder.release()
                Log.d(tag, "Audio capture stopped")
            }
        }
    }

    fun startReceiver() {
        if (!receiverRunning.compareAndSet(false, true)) return
        viewModelScope.launch(Dispatchers.IO) {
            try {
                Log.d(tag, "Receiver thread started")
                while (controller.isConnected()) {
                    try {
                        controller.receiveMessage()
                    } catch (e: java.net.SocketTimeoutException) {
                        // Server is silent when we send nothing — timeouts are
                        // normal idle periods, not a dead connection. Keep reading.
                        continue
                    }
                    // Handle server messages if needed in future
                }
            } catch (e: Exception) {
                Log.e(tag, "Receiver error", e)
                mutate { it.statusMessage = "Connection lost: ${e.message}" }
                disconnect()
            } finally {
                receiverRunning.set(false)
            }
        }
    }

    override fun onCleared() {
        super.onCleared()
        try {
            controller.close()
            Log.d(tag, "ViewModel cleared, controller closed")
        } catch (e: Exception) {
            Log.e(tag, "Error closing controller: ${e.message}")
        }
    }
}

/**
 * UI State: Single source of truth for the entire UI.
 * No more juggling multiple state variables in MainActivity!
 */
class UIState(
    @JvmField var connectionState: ConnectionState = ConnectionState.IDLE,
    @JvmField var statusMessage: String = "Ready to connect",
    @JvmField var isPaired: Boolean = false,
    @JvmField var isStreaming: Boolean = false,
    @JvmField var audioEnabled: Boolean = true,
    @JvmField var videoEnabled: Boolean = true,
    @JvmField var currentQuality: String = "High",
    @JvmField var loudnessLevel: Int = 0
)

enum class ConnectionState {
    IDLE,
    CONNECTING,
    CONNECTED,
    PAIRING,
    PAIRED,
    STREAMING,
    ERROR
}
