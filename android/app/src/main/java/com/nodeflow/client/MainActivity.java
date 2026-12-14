package com.nodeflow.client;

import android.Manifest;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.util.Log;
import android.view.View;
import android.widget.AdapterView;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.EditText;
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

import com.google.common.util.concurrent.ListenableFuture;
import com.google.mlkit.vision.barcode.BarcodeScanner;
import com.google.mlkit.vision.barcode.BarcodeScanning;
import com.google.mlkit.vision.barcode.common.Barcode;
import com.google.mlkit.vision.common.InputImage;

import java.util.concurrent.atomic.AtomicBoolean;

public class MainActivity extends AppCompatActivity {

    private static final String TAG = "NodeFlow";
    private PreviewView previewView;
    private EditText ipField;
    private EditText portField;
    private EditText codeField;
    private EditText qrCodeField;
    private Button toggleButton;
    private TextView statusText;
    private ProgressBar loudnessMeter;
    private Button muteToggle;
    private Button videoToggle;
    private Spinner qualitySpinner;

    private StreamingViewModel viewModel;
    private AppController controller;
    private final AtomicBoolean isPaired = new AtomicBoolean(false);
    private final AtomicBoolean videoEnabled = new AtomicBoolean(true);
    private final AtomicBoolean audioMuted = new AtomicBoolean(false);
    private final AtomicBoolean cameraEnabled = new AtomicBoolean(false);
    private boolean pairSetupDone = false;
    private ProcessCameraProvider cameraProvider;

    private volatile long lastVideoSentMs;
    private int dbgFrames;
    private final java.util.concurrent.ExecutorService frameSender =
            java.util.concurrent.Executors.newSingleThreadExecutor();
    private final java.util.concurrent.ExecutorService cameraExecutor =
            java.util.concurrent.Executors.newSingleThreadExecutor();
    private static final int VIDEO_MIN_INTERVAL_MS = 33; // ~30fps
    
    // Quality mapping for JPEG compression
    private int currentJpegQuality = 70; // Default MED quality
    private static final int QUALITY_LOW = 50;
    private static final int QUALITY_MED = 70;
    private static final int QUALITY_HIGH = 90;

    private ActivityResultLauncher<String[]> permissionLauncher;
    private boolean isScanning = false;
    private boolean pendingCameraEnable = false;
    private String pendingIp;
    private int pendingPort;
    private String pendingCode;
    private String activePairCode;
    private final AtomicBoolean connectInFlight = new AtomicBoolean(false);
    private volatile long connectInFlightAt;
    private android.content.SharedPreferences prefs;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);

        // Initialize ViewModel
        viewModel = new ViewModelProvider(this).get(StreamingViewModel.class);
        controller = viewModel.getController();
        prefs = getSharedPreferences("nodeflow", MODE_PRIVATE);

        previewView = findViewById(R.id.preview_view);
        ipField = findViewById(R.id.ip_field);
        portField = findViewById(R.id.port_field);
        codeField = findViewById(R.id.code_field);
        qrCodeField = findViewById(R.id.qr_code_field);
        toggleButton = findViewById(R.id.toggle_button);
        statusText = findViewById(R.id.status_text);
        loudnessMeter = findViewById(R.id.loudness_meter);
        muteToggle = findViewById(R.id.mic_toggle);
        videoToggle = findViewById(R.id.cam_toggle);
        qualitySpinner = findViewById(R.id.quality_spinner);

        setupQualitySpinner();

        permissionLauncher = registerForActivityResult(
                new ActivityResultContracts.RequestMultiplePermissions(),
                result -> {
                    if (Boolean.TRUE.equals(result.get(Manifest.permission.CAMERA)) && pendingCameraEnable) {
                        pendingCameraEnable = false;
                        toggleCamera();
                    } else if (!Boolean.TRUE.equals(result.get(Manifest.permission.CAMERA))) {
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

        muteToggle.setOnClickListener(v -> {
            if (!isPairedState()) {
                return;
            }
            audioMuted.set(!audioMuted.get());
            muteToggle.setText(audioMuted.get() ? "Mic Off" : "Mic On");
            if (controller.getState() == AppController.State.PAIRED || controller.getState() == AppController.State.STREAMING) {
                viewModel.toggleAudio(!audioMuted.get());
            }
        });

        videoToggle.setOnClickListener(v -> toggleCamera());

        if (!hasPermissions()) {
            permissionLauncher.launch(new String[]{Manifest.permission.CAMERA, Manifest.permission.RECORD_AUDIO});
        }

        handleIntent(getIntent());
        registerUiStateObserver();
        refreshUiForState();
        
        // Initialize button states
        muteToggle.setText("Mic On");
        videoToggle.setText("Cam: Off");
        statusText.setText("Camera off — tap Cam: On to scan & connect");
    }

    private void setupQualitySpinner() {
        ArrayAdapter<CharSequence> adapter = ArrayAdapter.createFromResource(this, R.array.quality_options, android.R.layout.simple_spinner_item);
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

    private boolean tryStartConnect() {
        long now = System.currentTimeMillis();
        if (connectInFlight.get() && now - connectInFlightAt > 15000) {
            Log.w(TAG, "Connect in-flight stale >15s, resetting");
            connectInFlight.set(false);
        }
        if (connectInFlight.compareAndSet(false, true)) {
            connectInFlightAt = now;
            return true;
        }
        return false;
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
        if (code.isEmpty() && pendingCode != null) {
            code = pendingCode;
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

        if (!tryStartConnect()) {
            Log.w(TAG, "Connect already in flight, ignoring");
            return;
        }
        Log.i(TAG, "Connect flow start: " + host + ":" + port + " code=" + code);
        pendingIp = host.trim();
        pendingPort = port;
        final String pairCode = code.trim().toUpperCase();
        pendingCode = pairCode;
        activePairCode = pairCode;

        toggleButton.setEnabled(false);
        toggleButton.setText("CONNECTING...");
        statusText.setText("Connecting to " + pendingIp + ":" + pendingPort + "...");
        refreshUiForState();

        // Use ViewModel coroutine for connection - replaced raw Thread
        viewModel.connect(pendingIp, pendingPort, pairCode);
    }

    private void registerUiStateObserver() {
        viewModel.uiStateLiveData.observe(this, new Observer<UIState>() {
            @Override
            public void onChanged(UIState uiState) {
                loudnessMeter.setProgress(uiState.loudnessLevel);
                if (uiState.connectionState == ConnectionState.PAIRED) {
                    connectInFlight.set(false);
                    isPaired.set(true);
                    statusText.setText("Connected successfully");
                    if (!pairSetupDone) {
                        pairSetupDone = true;
                        if (pendingIp != null && pendingPort > 0 && activePairCode != null) {
                            prefs.edit()
                                    .putString("host", pendingIp)
                                    .putInt("port", pendingPort)
                                    .putString("code", activePairCode)
                                    .apply();
                        }
                        // Start audio capture and receiver using ViewModel coroutines
                        viewModel.startAudioCapture();
                        viewModel.startReceiver();
                    }
                    refreshUiForState();
                } else if (uiState.connectionState == ConnectionState.ERROR) {
                    connectInFlight.set(false);
                    pairSetupDone = false;
                    isPaired.set(false);
                    statusText.setText("Error: " + uiState.statusMessage);
                    refreshUiForState();
                    viewModel.resetController();
                } else if (uiState.connectionState == ConnectionState.IDLE) {
                    pairSetupDone = false;
                    isPaired.set(false);
                } else if (uiState.connectionState == ConnectionState.CONNECTING) {
                    statusText.setText(uiState.statusMessage);
                }
            }
        });
    }

    private void stopStreaming() {
        connectInFlight.set(false);
        Log.i(TAG, "Disconnecting from server");
        pairSetupDone = false;
        isPaired.set(false);
        viewModel.stopStreaming();
        viewModel.disconnect();
        runOnUiThread(() -> {
            statusText.setText("Ready to connect");
            refreshUiForState();
        });
    }

    private void toggleCamera() {
        boolean enable = !cameraEnabled.get();
        cameraEnabled.set(enable);
        videoToggle.setText(enable ? "Cam: On" : "Cam: Off");
        if (enable) {
            if (hasPermissions()) {
                openCamera();
            } else {
                pendingCameraEnable = true;
                permissionLauncher.launch(new String[]{Manifest.permission.CAMERA, Manifest.permission.RECORD_AUDIO});
                cameraEnabled.set(false);
                videoToggle.setText("Cam: Off");
                return;
            }
            videoEnabled.set(true);
            if (isIdleState()) {
                String savedHost = prefs.getString("host", null);
                int savedPort = prefs.getInt("port", 0);
                String savedCode = prefs.getString("code", null);
                if (savedHost != null && savedPort > 0 && savedCode != null && savedCode.length() == 6) {
                    Log.i(TAG, "CamOn auto-connect saved=" + savedHost + ":" + savedPort);
                    applyConnectionFields(savedHost, String.valueOf(savedPort), savedCode, "saved:" + savedHost);
                    statusText.setText("Auto-connecting to " + savedHost + "...");
                    startConnectFlow();
                } else {
                    Log.i(TAG, "CamOn: no saved creds, scanning QR");
                    statusText.setText("Scanning for QR code...");
                }
            }
            if (isPairedState()) {
                viewModel.toggleVideo(true);
            }
        } else {
            isScanning = false;
            videoEnabled.set(false);
            if (cameraProvider != null) {
                cameraProvider.unbindAll();
            }
            if (isPairedState()) {
                stopStreaming();
            } else if (isIdleState()) {
                statusText.setText("Camera off — tap Cam: On to scan & connect");
            }
        }
        refreshUiForState();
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
                .setOutputImageFormat(ImageAnalysis.OUTPUT_IMAGE_FORMAT_RGBA_8888)
                .build();

        BarcodeScanner scanner = BarcodeScanning.getClient();

        // Analyzer does JPEG encode — keep it off the main thread.
        analysis.setAnalyzer(cameraExecutor, image -> {
            try {
                if (++dbgFrames % 60 == 0) {
                    Log.i(TAG, "Analyzer: state=" + controller.getState() + " video=" + videoEnabled.get() + " scanning=" + isScanning);
                }
                if (isScanning) {
                    processImageForQr(image, scanner);
                }
                
                if ((controller.getState() == AppController.State.PAIRED || controller.getState() == AppController.State.STREAMING) && videoEnabled.get()) {
                    long now = System.currentTimeMillis();
                    if (now - lastVideoSentMs >= VIDEO_MIN_INTERVAL_MS) {
                        byte[] jpeg = CameraFrames.toJpeg(image, currentJpegQuality);
                        if (jpeg.length > 0) {
                            lastVideoSentMs = now;
                            frameSender.execute(() -> {
                                try {
                                    controller.sendVideoFrame(jpeg);
                                } catch (Exception e) {
                                    Log.e(TAG, "Video send failed", e);
                                }
                            });
                        }
                    }
                }
            } catch (Exception e) {
                Log.e(TAG, "Analyzer error", e);
            } finally {
                image.close();
            }
        });

        cameraProvider = provider;
        provider.unbindAll();
        provider.bindToLifecycle(this, CameraSelector.DEFAULT_BACK_CAMERA, preview, analysis);
    }

    private void processImageForQr(ImageProxy image, BarcodeScanner scanner) {
        android.graphics.Bitmap bmp = CameraFrames.toBitmap(image);
        if (bmp == null) {
            return;
        }
        InputImage inputImage = InputImage.fromBitmap(bmp, image.getImageInfo().getRotationDegrees());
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
            statusText.setText("QR scanned — connecting...");
            Toast.makeText(this, "QR Scanned!", Toast.LENGTH_SHORT).show();
            if (isIdleState()) {
                startConnectFlow();
            }
        });
        Log.i(TAG, "QR scanned: host=" + pendingIp + " port=" + pendingPort + " code=" + code);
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
        pendingCode = code.trim().toUpperCase();
        String trimmedCode = pendingCode;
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

        toggleButton.setEnabled(idleOrError);
        toggleButton.setText(paired ? "Connected" : (state == AppController.State.CONNECTING ? "CONNECTING..." : "Connect"));
        muteToggle.setEnabled(paired);
        videoToggle.setEnabled(true);
        qualitySpinner.setEnabled(paired);
        ipField.setEnabled(idleOrError);
        portField.setEnabled(idleOrError);
        codeField.setEnabled(idleOrError);
        qrCodeField.setEnabled(idleOrError);

        isScanning = cameraEnabled.get() && idleOrError;

        float dimmed = paired ? 1.0f : 0.5f;
        muteToggle.setAlpha(dimmed);
        videoToggle.setAlpha(1.0f);
        qualitySpinner.setAlpha(dimmed);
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

    private String getFieldText(EditText field) {
        if (field == null || field.getText() == null) {
            return "";
        }
        return field.getText().toString().trim();
    }

    @Override
    protected void onDestroy() {
        frameSender.shutdown();
        cameraExecutor.shutdown();
        stopStreaming();
        super.onDestroy();
    }
}
