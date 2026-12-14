# Phase 1 Manual Testing Guide

## Overview
This guide covers the Phase 1 requirements that cannot be fully automated and require manual verification.

## Prerequisites
- Android device connected via ADB (wireless or USB)
- PC and device on same Wi-Fi network
- NodeFlow PC server running
- NodeFlow Android app installed

## Feature 4: Video Quality and Latency Verification

### Test Setup
1. Start PC NodeFlow server
2. Launch Android app and connect to PC
3. Use QR code or manual pairing

### Quality Assessment
**Test Procedure:**
1. Open PC NodeFlow window and observe video preview
2. Test each quality setting (LOW, MED, HIGH) via Android app
3. For each quality level, assess:
   - Image clarity and sharpness
   - Motion smoothness
   - Any artifacts or pixelation

**Expected Results:**
- LOW: Acceptable quality, lower bandwidth
- MED: Good balance of quality and performance
- HIGH: Best quality, may require more bandwidth
- Quality changes should be visible in real-time

**Pass Criteria:**
- All three quality levels produce usable video
- Quality changes are reflected immediately in PC preview
- No severe artifacts or corruption at any level

### Latency Measurement
**Test Procedure:**
1. Hold phone camera at a clock or timer
2. Observe the same clock in PC preview
3. Measure the time difference between movements

**Expected Results:**
- Latency should be < 500ms for local network
- Movements should appear reasonably synchronized
- No noticeable lag that affects usability

**Pass Criteria:**
- Latency < 500ms (preferably < 200ms on good Wi-Fi)
- No visible stuttering or freezing
- Smooth motion representation

## Feature 5: Audio Quality Verification

### Sample Rate Matching Test
**Test Procedure:**
1. Start streaming with audio enabled
2. Play known audio content (music, speech) on phone
3. Listen to PC audio output
4. Check for:
   - Normal pitch (no chipmunk effect)
   - Clear audio without distortion
   - Proper speed (no slow/fast playback)

**Expected Results:**
- Audio should sound natural
- No pitch shifting or speed changes
- Clear and intelligible

**Pass Criteria:**
- No chipmunk artifacts (pitch shifting)
- Audio plays at correct speed
- Clear quality without major distortion

### Mic Mute Toggle Test
**Test Procedure:**
1. Start streaming with audio enabled
2. Tap mute button on Android app
3. Verify audio stops on PC
4. Tap unmute button
5. Verify audio resumes on PC
6. Repeat multiple times

**Expected Results:**
- Mute immediately stops audio on PC
- Unmute immediately resumes audio
- Toggle works reliably every time

**Pass Criteria:**
- Mute/unmute works consistently
- No audio glitches during toggle
- UI button state matches actual audio state

## Feature 6: Reconnect and Resilience Testing

### Wi-Fi Disconnection Test
**Test Procedure:**
1. Start active streaming session
2. Disable Wi-Fi on phone (or move out of range)
3. Wait 10 seconds
4. Re-enable Wi-Fi
5. Check if app recovers or handles gracefully

**Expected Results:**
- App should not crash
- App should detect disconnection
- App should either auto-reconnect or show clear error state
- Manual reconnection should work

**Pass Criteria:**
- No crash on Wi-Fi loss
- Graceful error handling
- Ability to reconnect without restarting app

### App Backgrounding Test
**Test Procedure:**
1. Start active streaming session
2. Press home button to background app
3. Wait 10-30 seconds
4. Return to app
5. Check if streaming continues or recovers

**Expected Results:**
- App should not crash when backgrounded
- App should handle lifecycle properly
- Streaming should either continue or recover gracefully

**Pass Criteria:**
- No crash on background/foreground
- Proper state management
- No orphaned threads or memory leaks

### Phone Rotation Test
**Test Procedure:**
1. Start active streaming session
2. Rotate phone between portrait and landscape
3. Check app behavior after each rotation
4. Verify streaming continues or recovers

**Expected Results:**
- App should handle rotation without crashing
- UI should adapt to new orientation
- Streaming should continue seamlessly

**Pass Criteria:**
- No crash on rotation
- UI updates correctly
- No interruption to streaming

## 30+ Minute Stability Test

### Test Procedure
1. Start streaming session
2. Let it run continuously for 30+ minutes
3. Monitor for:
   - App crashes
   - PC server crashes
   - Memory leaks (gradual slowdown)
   - Connection drops
   - Quality degradation over time

**Expected Results:**
- No crashes on either device
- Consistent performance throughout
- No memory leaks or gradual degradation
- Stable connection quality

**Pass Criteria:**
- 30+ minute session without crashes
- Consistent video/audio quality
- No memory leaks or performance degradation
- Stable connection throughout

## Test Results Recording

Use this template to record results:

```
## Test Results - [Date]

### Video Quality
- LOW: [PASS/FAIL] - Notes:
- MED: [PASS/FAIL] - Notes:
- HIGH: [PASS/FAIL] - Notes:
- Latency: [XXms] - Notes:

### Audio Quality
- Sample Rate: [PASS/FAIL] - Notes:
- Mute Toggle: [PASS/FAIL] - Notes:

### Resilience
- Wi-Fi Disconnect: [PASS/FAIL] - Notes:
- App Backgrounding: [PASS/FAIL] - Notes:
- Phone Rotation: [PASS/FAIL] - Notes:

### Stability
- 30+ Minute Test: [PASS/FAIL] - Notes:
- Duration: [XX minutes]
- Issues: [None/Memory leak/Crash/Other]

### Overall Phase 1 Status
- Complete: [YES/NO]
- Blockers: [List any remaining issues]
```

## Troubleshooting

### Common Issues

**Video appears frozen:**
- Check network connection
- Verify PC server is running
- Check Android app logs for errors

**Audio has chipmunk effect:**
- Verify sample rate matching (44.1 kHz)
- Check audio buffer settings
- Restart both app and server

**App crashes on rotation:**
- Check ViewModel lifecycle handling
- Verify proper coroutine cancellation
- Review MainActivity configuration

**Memory leaks detected:**
- Check for unreleased resources
- Verify proper cleanup in ViewModel
- Monitor with Android Profiler

## Final Verification

Phase 1 is complete when:
- ✅ All automated tests pass
- ✅ Video quality acceptable at all levels
- ✅ Audio quality with no pitch issues
- ✅ All resilience scenarios handled gracefully
- ✅ 30+ minute stability session successful
- ✅ No crashes, memory leaks, or connection issues

Document any issues found and create fixes before considering Phase 1 complete.