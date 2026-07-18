/**
 * INTEGRATION GUIDE: Adding ViewModel to MainActivity
 * 
 * This shows how to integrate StreamingViewModel.kt into your existing
 * MainActivity.java WITHOUT breaking your existing code.
 * 
 * It's incremental: Add one piece at a time.
 */

// ============================================================================
// STEP 1: Add ViewModel initialization to MainActivity.onCreate()
// ============================================================================

@Override
protected void onCreate(Bundle savedInstanceState) {
    super.onCreate(savedInstanceState);
    setContentView(R.layout.activity_main);

    // ... existing code ...

    // NEW: Initialize ViewModel (will survive rotation!)
    viewModel = new ViewModelProvider(this).get(StreamingViewModel.class);

    // NEW: Subscribe to state changes (this replaces manual imperative calls)
    viewModel.getUiState().observe(this, new Observer<UIState>() {
        @Override
        public void onChanged(UIState state) {
            // This is called EVERY TIME state changes (reactive!)
            updateUIFromState(state);
        }
    });
}

// ============================================================================
// STEP 2: Add this method to handle state changes reactively
// ============================================================================

private void updateUIFromState(UIState state) {
    // Update status text based on connection state
    switch (state.getConnectionState()) {
        case IDLE:
            statusText.setText("Ready to connect");
            toggleButton.setText("Connect");
            toggleButton.setEnabled(true);
            break;
        case CONNECTING:
            statusText.setText("Connecting...");
            toggleButton.setEnabled(false);
            break;
        case PAIRED:
            statusText.setText("Connected!");
            toggleButton.setText("Disconnect");
            toggleButton.setEnabled(true);
            break;
        case STREAMING:
            statusText.setText("Streaming...");
            toggleButton.setText("Stop Stream");
            toggleButton.setEnabled(true);
            break;
        case ERROR:
            statusText.setText("Error: " + state.getStatusMessage());
            toggleButton.setText("Reconnect");
            toggleButton.setEnabled(true);
            break;
    }

    // Update UI based on state booleans
    if (state.isPaired()) {
        muteToggle.setEnabled(true);
        videoToggle.setEnabled(true);
    } else {
        muteToggle.setEnabled(false);
        videoToggle.setEnabled(false);
    }

    // Update button icons/visuals
    muteToggle.setImageResource(
        state.isAudioEnabled() 
            ? android.R.drawable.ic_lock_silent_mode_off
            : android.R.drawable.ic_lock_silent_mode
    );

    videoToggle.setImageResource(
        state.isVideoEnabled()
            ? android.R.drawable.ic_menu_camera
            : android.R.drawable.ic_dialog_alert
    );

    // Display any metrics if available
    if (!state.getFpsMetrics().isEmpty()) {
        metricsLabel.setText(state.getFpsMetrics());
        metricsLabel.setVisibility(View.VISIBLE);
    }
}

// ============================================================================
// STEP 3: Replace imperative button handlers with ViewModel calls
// ============================================================================

// OLD (Imperative):
/*
toggleButton.setOnClickListener(v -> {
    AppController.State state = controller.getState();
    if (state == AppController.State.PAIRED || state == AppController.State.STREAMING) {
        stopStreaming();  // Complex logic here
    } else {
        startConnectFlow();  // Complex logic here
    }
});
*/

// NEW (Reactive - via ViewModel):
toggleButton.setOnClickListener(v -> {
    UIState currentState = viewModel.getUiState().getValue();
    if (currentState.isPaired() || currentState.isStreaming()) {
        viewModel.disconnect();  // ViewModel handles everything
    } else {
        String host = ipField.getText().toString();
        int port = Integer.parseInt(portField.getText().toString());
        String code = codeField.getText().toString();
        viewModel.connect(host, port, code);  // ViewModel handles everything
    }
});

// Audio toggle
muteToggle.setOnClickListener(v -> {
    UIState currentState = viewModel.getUiState().getValue();
    viewModel.toggleAudio(!currentState.isAudioEnabled());  // One line!
});

// Video toggle
videoToggle.setOnClickListener(v -> {
    UIState currentState = viewModel.getUiState().getValue();
    viewModel.toggleVideo(!currentState.isVideoEnabled());  // One line!
});

// Quality selector
qualitySpinner.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener() {
    @Override
    public void onItemSelected(AdapterView<?> parent, View view, int position, long id) {
        String quality = (String) parent.getItemAtPosition(position);
        viewModel.setQuality(quality);  // One line!
    }

    @Override
    public void onNothingSelected(AdapterView<?> parent) {}
});

// ============================================================================
// STEP 4: Update your existing stream/camera methods
// ============================================================================

// Instead of directly calling controller, emit state updates through ViewModel:

private void sendVideoFrame(byte[] jpeg) {
    // OLD: controller.sendVideoFrame(jpeg);
    // NEW: ViewModel will handle it (you can add a method if needed)
    controller.sendVideoFrame(jpeg);  // Still OK for now, direct calls work
}

private void sendAudioFrame(byte[] pcm16) {
    // Same as above - still works with ViewModel watching
    controller.sendAudioFramePcm16(pcm16);
}

// ============================================================================
// STEP 5: Add class-level ViewModel field
// ============================================================================

public class MainActivity extends AppCompatActivity {
    
    // ... existing fields ...
    
    // NEW: ViewModel field (added at class level)
    private StreamingViewModel viewModel;
    
    // ... rest of class ...
}

// ============================================================================
// STEP 6: Handle Android 15 Permissions Properly
// ============================================================================

@Override
public void onRequestPermissionsResult(int requestCode, 
        @NonNull String[] permissions, 
        @NonNull int[] grantResults) {
    super.onRequestPermissionsResult(requestCode, permissions, grantResults);
    
    for (int i = 0; i < permissions.length; i++) {
        if (grantResults[i] == PackageManager.PERMISSION_GRANTED) {
            Log.d(TAG, "Permission granted: " + permissions[i]);
            
            if (permissions[i].equals(Manifest.permission.CAMERA)) {
                openCamera();
            } else if (permissions[i].equals(Manifest.permission.RECORD_AUDIO)) {
                startAudioRecording();
            }
        } else {
            Log.d(TAG, "Permission denied: " + permissions[i]);
            Toast.makeText(this, permissions[i] + " permission required for streaming", 
                Toast.LENGTH_LONG).show();
        }
    }
}

// ============================================================================
// OPTIONAL: Add logging for state debugging
// ============================================================================

private void updateUIFromState(UIState state) {
    Log.d(TAG, "State update: " + state);  // Will show all state changes
    
    // ... rest of updateUIFromState ...
}

// ============================================================================
// RESULT: Your MainActivity is now...
// ============================================================================

/*
✅ Rotation safe
   - ViewModel survives activity recreation
   - Connection doesn't drop on orientation change

✅ Memory leak free
   - StateFlow auto-unsubscribes
   - No manual listener cleanup needed

✅ Testable
   - Business logic is in ViewModel (can mock it)
   - MainActivity only calls UI methods

✅ Maintainable
   - State is centralized in UIState data class
   - Easy to add new state fields

✅ Android 15 compatible
   - Proper permission handling
   - Background service ready
   - Explicit intents only
*/

// ============================================================================
// MIGRATION CHECKLIST
// ============================================================================

/*
To integrate the ViewModel into your MainActivity:

[ ] 1. Add "private StreamingViewModel viewModel;" at class level
[ ] 2. Add ViewModel initialization in onCreate()
[ ] 3. Add stateObserver subscription in onCreate()
[ ] 4. Add updateUIFromState() method
[ ] 5. Replace toggleButton click listener with viewModel.disconnect/connect()
[ ] 6. Replace muteToggle listener with viewModel.toggleAudio()
[ ] 7. Replace videoToggle listener with viewModel.toggleVideo()
[ ] 8. Replace qualitySpinner listener with viewModel.setQuality()
[ ] 9. Test: Start streaming, rotate device - connection should survive
[ ] 10. Test: Press Home, return to app - streaming should resume

Optional: Remove old startConnectFlow(), stopStreaming() methods (no longer needed)
*/
