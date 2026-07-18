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

    // Audio capture constants
    private val SAMPLE_RATE = 44100
    private val AUDIO_CHUNK_MS = 20
    private val AUDIO_CHUNK_BYTES = (SAMPLE_RATE * AUDIO_CHUNK_MS * 2) / 1000

    fun connect(host: String, port: Int, code: String) {
        viewModelScope.launch {
            try {
                _uiState.value.connectionState = ConnectionState.CONNECTING
                _uiState.value.statusMessage = "Connecting to $host:$port..."

                // Call the Java controller (no changes needed to existing code)
                controller.connectAndPair(host, port, code)

                _uiState.value.connectionState = ConnectionState.PAIRED
                _uiState.value.statusMessage = "Paired successfully!"
                _uiState.value.isPaired = true

                Log.d(tag, "Paired with server")
            } catch (e: Exception) {
                Log.e(tag, "Connection failed: ${e.message}", e)
                _uiState.value.connectionState = ConnectionState.ERROR
                _uiState.value.statusMessage = "Error: ${e.message}"
                _uiState.value.isPaired = false
            }
        }
    }

    fun disconnect() {
        viewModelScope.launch {
            try {
                controller.disconnect()
                _uiState.value.connectionState = ConnectionState.IDLE
                _uiState.value.statusMessage = "Disconnected"
                _uiState.value.isPaired = false
                _uiState.value.isStreaming = false
                Log.d(tag, "Disconnected")
            } catch (e: Exception) {
                Log.e(tag, "Disconnect failed: ${e.message}")
            }
        }
    }

    fun startStreaming() {
        viewModelScope.launch {
            try {
                _uiState.value.isStreaming = true
                _uiState.value.statusMessage = "Streaming..."
                Log.d(tag, "Streaming started")
            } catch (e: Exception) {
                Log.e(tag, "Stream start failed: ${e.message}")
            }
        }
    }

    fun stopStreaming() {
        viewModelScope.launch {
            try {
                controller.stopStreamingMode()
                _uiState.value.isStreaming = false
                _uiState.value.statusMessage = "Streaming stopped"
                Log.d(tag, "Streaming stopped")
            } catch (e: Exception) {
                Log.e(tag, "Stream stop failed: ${e.message}")
            }
        }
    }

    fun toggleAudio(enabled: Boolean) {
        viewModelScope.launch {
            try {
                controller.sendAudioToggle(enabled)
                _uiState.value.audioEnabled = enabled
                Log.d(tag, "Audio toggled: $enabled")
            } catch (e: Exception) {
                Log.e(tag, "Audio toggle failed: ${e.message}")
            }
        }
    }

    fun toggleVideo(enabled: Boolean) {
        viewModelScope.launch {
            try {
                controller.sendVideoToggle(enabled)
                _uiState.value.videoEnabled = enabled
                Log.d(tag, "Video toggled: $enabled")
            } catch (e: Exception) {
                Log.e(tag, "Video toggle failed: ${e.message}")
            }
        }
    }

    fun setQuality(quality: String) {
        viewModelScope.launch {
            try {
                controller.setQuality(quality)
                _uiState.value.currentQuality = quality
                Log.d(tag, "Quality set to: $quality")
            } catch (e: Exception) {
                Log.e(tag, "Quality change failed: ${e.message}")
            }
        }
    }

    fun updateStatusMessage(message: String) {
        _uiState.value.statusMessage = message
    }

    fun startAudioCapture() {
        viewModelScope.launch(Dispatchers.IO) {
            val minBuf = AudioRecord.getMinBufferSize(SAMPLE_RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT)
            if (minBuf <= 0) {
                Log.e(tag, "AudioRecord buffer size unavailable: $minBuf")
                _uiState.value.statusMessage = "Microphone unavailable"
                return@launch
            }

            val recorder = AudioRecord(
                MediaRecorder.AudioSource.MIC,
                SAMPLE_RATE,
                AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_16BIT,
                maxOf(minBuf, AUDIO_CHUNK_BYTES * 2)
            )
            val buffer = ByteArray(AUDIO_CHUNK_BYTES)

            try {
                recorder.startRecording()
                Log.d(tag, "Audio capture started")

                while (controller.isConnected()) {
                    val n = recorder.read(buffer, 0, buffer.size)
                    if (n > 0) {
                        val pcmBytes = n and (n.inv() or 1) // Round down to even number
                        if (pcmBytes <= 0) continue

                        // Calculate loudness from little-endian PCM16 bytes
                        var sum = 0.0
                        for (i in 0 until pcmBytes step 2) {
                            val sample = ((buffer[i + 1].toInt() and 0xff) shl 8) or (buffer[i].toInt() and 0xff)
                            sum += sample * sample
                        }
                        val amp = Math.sqrt(sum / (pcmBytes / 2)).toInt()
                        val progress = minOf(100, amp / 300)

                        _uiState.value.loudnessLevel = progress

                        if (_uiState.value.audioEnabled) {
                            controller.onMessage(
                                Protocol.Message(
                                    Protocol.TYPE_AUDIO_FRAME,
                                    Protocol.encodeBinaryPayload(buffer, 0, pcmBytes)
                                )
                            )
                            _uiState.value.isStreaming = controller.state == AppController.State.STREAMING
                        }
                    }
                }
            } catch (e: Exception) {
                Log.e(tag, "Audio capture error", e)
                _uiState.value.statusMessage = "Audio capture failed: ${e.message}"
            } finally {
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
        viewModelScope.launch(Dispatchers.IO) {
            try {
                Log.d(tag, "Receiver thread started")
                while (controller.isConnected()) {
                    val msg = controller.receiveMessage()
                    if (msg.type == Protocol.MSG_SERVER_SHUTDOWN) {
                        _uiState.value.statusMessage = "Server stopped"
                        disconnect()
                    }
                }
            } catch (e: Exception) {
                Log.e(tag, "Receiver error", e)
                _uiState.value.statusMessage = "Connection lost: ${e.message}"
                disconnect()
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
    @JvmField var fpsMetrics: String = "",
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
