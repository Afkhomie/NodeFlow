package com.nodeflow.client;

import android.Manifest;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.media.AudioFormat;
import android.media.AudioRecord;
import android.media.MediaRecorder;
import android.net.Uri;
import android.os.Bundle;
import android.util.Log;
import android.view.View;
import android.widget.AdapterView;
import android.widget.ArrayAdapter;
import android.widget.ImageButton;
import android.widget.ProgressBar;
import android.widget.Spinner;
import android.widget.TextView;
import android.widget.Toast;

import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.annotation.NonNull;
import androidx.appcompat.app.AppCompatActivity;
import androidx.camera.core.CameraSelector;
import androidx.camera.core.ImageAnalysis;
import androidx.camera.core.ImageProxy;
import androidx.camera.core.Preview;
import androidx.camera.lifecycle.ProcessCameraProvider;
import androidx.camera.view.PreviewView;
import androidx.core.content.ContextCompat;
import androidx.lifecycle.ViewModelProvider;
import androidx.lifecycle.Observer;

import com.google.android.material.button.MaterialButton;
import com.google.android.material.textfield.TextInputEditText;
import com.google.common.util.concurrent.ListenableFuture;
import com.google.mlkit.vision.barcode.BarcodeScanner;
import com.google.mlkit.vision.barcode.BarcodeScanning;
import com.google.mlkit.vision.barcode.common.Barcode;
import com.google.mlkit.vision.common.InputImage;

import java.io.IOException;
import java.util.List;
import java.util.concurrent.atomic.AtomicBoolean;

public class MainActivity extends AppCompatActivity {

    private static final String TAG = "NodeFlow";
    private PreviewView previewView;
    private TextInputEditText ipField;
    private TextInputEditText portField;
    private TextInputEditText codeField;
    private TextInputEditText qrCodeField;
    private MaterialButton toggleButton;
    private MaterialButton scanButton;
    private TextView statusText;
    private ProgressBar loudnessMeter;
    private ImageButton muteToggle;
    private ImageButton videoToggle;
    private ImageButton menuButton;
    private View advancedSettingsCard;
    private Spinner qualitySpinner;

    private StreamingViewModel viewModel;
    private final AppController controller = new AppController();
    private final AtomicBoolean streaming = new AtomicBoolean(false);
    private final AtomicBoolean isPaired = new AtomicBoolean(false);
    private final AtomicBoolean videoEnabled = new AtomicBoolean(true);
    private final AtomicBoolean audioMuted = new AtomicBoolean(false);

    private volatile long lastVideoSentMs;
    private static final int VIDEO_MIN_INTERVAL_MS = 33; // ~30fps
    
    // Quality mapping for JPEG compression
    private int currentJpegQuality = 70; // Default MED quality
    private static final int QUALITY_LOW = 50;
    private static final int QUALITY_MED = 70;
    private static final int QUALITY_HIGH = 90;

    private ActivityResultLauncher<String[]> permissionLauncher;
    private boolean isScanning = false;
    private String pendingIp;
    private int pendingPort;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);

        // Initialize ViewModel
        viewModel = new ViewModelProvider(this).get(StreamingViewModel.class);

        previewView = findViewById(R.id.preview_view);
        ipField = findViewById(R.id.ip_field);
        portField = findViewById(R.id.port_field);
        codeField = findViewById(R.id.code_field);
        qrCodeField = findViewById(R.id.qr_code_field);
        toggleButton = findViewById(R.id.toggle_button);
        scanButton = findViewById(R.id.scan_button);
        statusText = findViewById(R.id.status_text);
        loudnessMeter = findViewById(R.id.loudness_meter);
        muteToggle = findViewById(R.id.mic_toggle);
        videoToggle = findViewById(R.id.cam_toggle);
        menuButton = findViewById(R.id.menu_button);
        advancedSettingsCard = findViewById(R.id.advanced_settings_card);
        qualitySpinner = findViewById(R.id.quality_spinner);

        setupQualitySpinner();

        permissionLauncher = registerForActivityResult(
                new ActivityResultContracts.RequestMultiplePermissions(),
                result -> {
                    if (Boolean.TRUE.equals(result.get(Manifest.permission.CAMERA))) {
                        openCamera();
                    } else {
                        Toast.makeText(this, "Camera permission required", Toast.LENGTH_LONG).show();
                    }
                    if (!Boolean.TRUE.equals(result.get(Manifest.permission.RECORD_AUDIO))) {
                        Toast.makeText(this, "Microphone permission required", Toast.LENGTH_LONG).show();
                    }
                });

        toggleButton.setOnClickListener(v -> {
            AppController.State state = controller.getState();
            if (state == AppController.State.PAIRED || state == AppController.State.STREAMING) {
                stopStreaming();
            } else if (state == AppController.State.IDLE || state == AppController.State.ERROR) {
                startConnectFlow();
            }
        });

        menuButton.setOnClickListener(v -> {
            int visibility = advancedSettingsCard.getVisibility() == View.VISIBLE ? View.GONE : View.VISIBLE;
            advancedSettingsCard.setVisibility(visibility);
        });

        scanButton.setOnClickListener(v -> {
            if (!isIdleState()) {
                Toast.makeText(this, "Scan is only available while idle", Toast.LENGTH_SHORT).show();
                return;
            }
            isScanning = !isScanning;
            scanButton.setText(isScanning ? "STOP SCAN" : "SCAN");
            statusText.setText(isScanning ? "Scanning for QR code..." : "Idle");
        });

        muteToggle.setOnClickListener(v -> {
            if (!isPairedState()) {
                return;
            }
            audioMuted.set(!audioMuted.get());
            muteToggle.setImageResource(audioMuted.get() ? android.R.drawable.ic_lock_silent_mode : android.R.drawable.ic_lock_silent_mode_off);
            if (controller.getState() == AppController.State.PAIRED || controller.getState() == AppController.State.STREAMING) {
                viewModel.toggleAudio(!audioMuted.get());
            }
        });

        videoToggle.setOnClickListener(v -> {
            if (!isPairedState()) {
                return;
            }
            videoEnabled.set(!videoEnabled.get());
            videoToggle.setAlpha(videoEnabled.get() ? 1.0f : 0.4f);
            if (controller.getState() == AppController.State.PAIRED || controller.getState() == AppController.State.STREAMING) {
                viewModel.toggleVideo(videoEnabled.get());
            }
        });

        if (hasPermissions()) {
            openCamera();
        } else {
            permissionLauncher.launch(new String[]{Manifest.permission.CAMERA, Manifest.permission.RECORD_AUDIO});
        }

        handleIntent(getIntent());
        refreshUiForState();
    }

    private void setupQualitySpinner() {
        String[] options = {"LOW", "MED", "HIGH"};
        ArrayAdapter<String> adapter = new ArrayAdapter<>(this, android.R.layout.simple_spinner_item, options);
        adapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        qualitySpinner.setAdapter(adapter);
        qualitySpinner.setSelection(1);

        qualitySpinner.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener() {
            @Override
            public void onItemSelected(AdapterView<?> parent, View view, int position, long id) {
                if (isPaired.get()) {
                    String q = position == 0 ? "LOW" : (position == 1 ? "MED" : "HIGH");
                    // Map quality to JPEG compression values
                    switch (position) {
                        case 0: // LOW
                            currentJpegQuality = QUALITY_LOW;
                            break;
                        case 1: // MED
                            currentJpegQuality = QUALITY_MED;
                            break;
                        case 2: // HIGH
                            currentJpegQuality = QUALITY_HIGH;
                            break;
                    }
                    viewModel.setQuality(q);
                    Log.i(TAG, "Quality changed to: " + q + " (JPEG quality: " + currentJpegQuality + ")");
                }
            }
            @Override
            public void onNothingSelected(AdapterView<?> parent) {}
        });
    }

    private boolean hasPermissions() {
        return ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED
                && ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED;
    }

    private void handleIntent(Intent intent) {
        if (intent != null && Intent.ACTION_VIEW.equals(intent.getAction())) {
            Uri data = intent.getData();
            if (data != null) {
                String host = data.getQueryParameter("host");
                String portStr = data.getQueryParameter("port");
                String code = data.getQueryParameter("code");
                if (host != null && portStr != null && code != null) {
                    applyConnectionFields(host, portStr, code, host + ":" + portStr + ":" + code);
                    Log.i(TAG, "QR deep link parsed: host=" + pendingIp + " port=" + pendingPort + " code=" + code);
                }
            }
        }
    }

    private void startConnectFlow() {
        String host = getFieldText(ipField);
        String portText = getFieldText(portField);
        String code = getFieldText(codeField);

        if (host.isEmpty() && pendingIp != null) {
            host = pendingIp;
        }
        if (portText.isEmpty() && pendingPort > 0) {
            portText = String.valueOf(pendingPort);
        }
        if (code.isEmpty()) {
            code = getFieldText(qrCodeField);
        }

        if (host.isEmpty()) {
            Toast.makeText(this, "Enter or scan IP address", Toast.LENGTH_SHORT).show();
            return;
        }
        if (portText.isEmpty()) {
            Toast.makeText(this, "Enter or scan port", Toast.LENGTH_SHORT).show();
            return;
        }
        if (code.length() != 6) {
            Toast.makeText(this, "Enter 6-digit code", Toast.LENGTH_SHORT).show();
            return;
        }

        int port;
        try {
            port = Integer.parseInt(portText.trim());
        } catch (NumberFormatException e) {
            Toast.makeText(this, "Port must be a number", Toast.LENGTH_SHORT).show();
            return;
        }

        pendingIp = host.trim();
        pendingPort = port;
        final String pairCode = code.trim().toUpperCase();

        toggleButton.setEnabled(false);
        toggleButton.setText("CONNECTING...");
        statusText.setText("Connecting to " + pendingIp + ":" + pendingPort + "...");
        refreshUiForState();

        // Use ViewModel coroutine for connection - replaced raw Thread
        viewModel.connect(pendingIp, pendingPort, pairCode);
        
        // Observe the connection result via ViewModel state LiveData
        viewModel.uiStateLiveData.observe(this, new Observer<UIState>() {
            @Override
            public void onChanged(UIState uiState) {
                if (uiState.connectionState == ConnectionState.PAIRED) {
                    isPaired.set(true);
                    statusText.setText("Handshake OK: ready for audio");
                    refreshUiForState();
                    // Start audio capture and receiver using ViewModel coroutines
                    viewModel.startAudioCapture();
                    viewModel.startReceiver();
                } else if (uiState.connectionState == ConnectionState.ERROR) {
                    streaming.set(false);
                    isPaired.set(false);
                    statusText.setText("Error: " + uiState.statusMessage);
                    refreshUiForState();
                    controller.reset();
                } else if (uiState.connectionState == ConnectionState.CONNECTING) {
                    statusText.setText(uiState.statusMessage);
                }
            }
        });
    }

    private void stopStreaming() {
        Log.i(TAG, "Disconnecting from server");
        streaming.set(false);
        isPaired.set(false);
        controller.stopStreamingMode();
        viewModel.disconnect();
        runOnUiThread(() -> {
            statusText.setText("Disconnected");
            refreshUiForState();
        });
    }

    private void openCamera() {
        ListenableFuture<ProcessCameraProvider> future = ProcessCameraProvider.getInstance(this);
        future.addListener(() -> {
            try {
                ProcessCameraProvider provider = future.get();
                bindCamera(provider);
            } catch (Exception e) {
                Log.e(TAG, "Camera init failed", e);
            }
        }, ContextCompat.getMainExecutor(this));
    }

    private void bindCamera(ProcessCameraProvider provider) {
        Preview preview = new Preview.Builder().build();
        preview.setSurfaceProvider(previewView.getSurfaceProvider());

        ImageAnalysis analysis = new ImageAnalysis.Builder()
                .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
                .build();

        BarcodeScanner scanner = BarcodeScanning.getClient();

        // Use main thread executor for camera analysis - replaced custom cameraExecutor
        analysis.setAnalyzer(ContextCompat.getMainExecutor(this), image -> {
            try {
                if (isScanning) {
                    processImageForQr(image, scanner);
                }
                
                if ((controller.getState() == AppController.State.PAIRED || controller.getState() == AppController.State.STREAMING) && videoEnabled.get()) {
                    long now = System.currentTimeMillis();
                    if (now - lastVideoSentMs >= VIDEO_MIN_INTERVAL_MS) {
                        byte[] jpeg = CameraFrames.toJpeg(image, currentJpegQuality);
                        if (jpeg.length > 0) {
                            lastVideoSentMs = now;
                            controller.sendVideoFrame(jpeg);
                        }
                    }
                }
            } catch (Exception e) {
                Log.e(TAG, "Analyzer error", e);
                handleTransportFailure("Streaming error: " + e.getMessage());
            } finally {
                image.close();
            }
        });

        provider.unbindAll();
        provider.bindToLifecycle(this, CameraSelector.DEFAULT_BACK_CAMERA, preview, analysis);
    }

    private void processImageForQr(ImageProxy image, BarcodeScanner scanner) {
        @SuppressWarnings("UnsafeOptInUsageError")
        InputImage inputImage = InputImage.fromMediaImage(image.getImage(), image.getImageInfo().getRotationDegrees());
        scanner.process(inputImage)
                .addOnSuccessListener(barcodes -> {
                    for (Barcode barcode : barcodes) {
                        String raw = barcode.getRawValue();
                        if (raw != null) {
                            applyScannedConnection(raw.trim());
                        }
                    }
                });
    }

    private void applyScannedConnection(String raw) {
        if (raw.isEmpty()) {
            return;
        }

        String host = null;
        String portText = null;
        String code = null;

        if (raw.startsWith("nodeflow://connect")) {
            Uri uri = Uri.parse(raw);
            host = uri.getQueryParameter("host");
            portText = uri.getQueryParameter("port");
            code = uri.getQueryParameter("code");
        } else {
            String[] parts = raw.split(":");
            if (parts.length >= 3) {
                host = parts[0].trim();
                portText = parts[1].trim();
                code = parts[2].trim();
            }
        }

        if (host == null || portText == null || code == null) {
            return;
        }

        applyConnectionFields(host, portText, code, raw);
        runOnUiThread(() -> {
            isScanning = false;
            scanButton.setText("SCAN");
            statusText.setText("QR Scanned: Ready to connect");
            Toast.makeText(this, "QR Scanned!", Toast.LENGTH_SHORT).show();
        });
        Log.i(TAG, "QR scanned: host=" + pendingIp + " port=" + pendingPort + " code=" + code);
    }

    private void handleTransportFailure(String message) {
        streaming.set(false);
        isPaired.set(false);
        controller.reset();
        runOnUiThread(() -> {
            statusText.setText(message);
            refreshUiForState();
        });
    }

    private void applyConnectionFields(String host, String portText, String code, String rawText) {
        int parsedPort;
        try {
            parsedPort = Integer.parseInt(portText.trim());
        } catch (NumberFormatException e) {
            return;
        }

        pendingIp = host.trim();
        pendingPort = parsedPort;
        String trimmedCode = code.trim().toUpperCase();
        runOnUiThread(() -> {
            ipField.setText(pendingIp);
            portField.setText(String.valueOf(pendingPort));
            codeField.setText(trimmedCode);
            qrCodeField.setText(rawText);
        });
    }

    private void refreshUiForState() {
        AppController.State state = controller.getState();
        boolean idleOrError = state == AppController.State.IDLE || state == AppController.State.ERROR;
        boolean paired = state == AppController.State.PAIRED || state == AppController.State.STREAMING;
        boolean pairing = state == AppController.State.CONNECTING || state == AppController.State.CONNECTED || state == AppController.State.PAIRING;

        toggleButton.setEnabled(idleOrError || paired);
        toggleButton.setText(paired ? "DISCONNECT" : (state == AppController.State.CONNECTING ? "CONNECTING..." : "CONNECT"));
        scanButton.setEnabled(idleOrError);
        muteToggle.setEnabled(paired);
        videoToggle.setEnabled(paired);
        qualitySpinner.setEnabled(paired);
        ipField.setEnabled(idleOrError);
        portField.setEnabled(idleOrError);
        codeField.setEnabled(idleOrError);
        qrCodeField.setEnabled(idleOrError);
        advancedSettingsCard.setEnabled(idleOrError);
        menuButton.setEnabled(idleOrError || paired || pairing);

        float dimmed = paired ? 1.0f : 0.45f;
        muteToggle.setAlpha(dimmed);
        videoToggle.setAlpha(dimmed);
        qualitySpinner.setAlpha(dimmed);
        scanButton.setAlpha(idleOrError ? 1.0f : 0.45f);
        if (state == AppController.State.IDLE) {
            loudnessMeter.setProgress(0);
        }
    }

    private boolean isIdleState() {
        AppController.State state = controller.getState();
        return state == AppController.State.IDLE || state == AppController.State.ERROR;
    }

    private boolean isPairedState() {
        AppController.State state = controller.getState();
        return state == AppController.State.PAIRED || state == AppController.State.STREAMING;
    }

    private String getFieldText(TextInputEditText field) {
        if (field == null || field.getText() == null) {
            return "";
        }
        return field.getText().toString().trim();
    }

    @Override
    protected void onDestroy() {
        stopStreaming();
        controller.close();
        super.onDestroy();
    }
}
