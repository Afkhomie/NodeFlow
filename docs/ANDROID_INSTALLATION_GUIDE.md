# Android 15 + Play Protect Installation Guide

## 📱 What You'll See When Installing

### Scenario 1: Play Protect Blocks It (90% Chance)

```
┌─────────────────────────────────────────────┐
│  Google Play Protect                        │
├─────────────────────────────────────────────┤
│  Blocked by Play Protect                    │
│                                             │
│  This app may harm your device.             │
│  Learn more about the risks                 │
│                                             │
│  NodeFlow                                   │
│  Version 1.0                                │
│                                             │
│  [More details ▼]  [Cancel]  [Install...]  │
└─────────────────────────────────────────────┘
```

**What's happening?**
- Google Play Protect doesn't recognize your APK (normal for developer builds)
- It's not a "virus warning"—it's a "I don't know this developer" warning
- **YOU are the developer**, so it's safe

**What to do:**
1. Click **"More details ▼"** (optional, for info)
2. Click **"Install anyway"** (or sometimes hidden under the dropdown)

---

### Scenario 2: Permission Requests

```
┌──────────────────────────────────────────┐
│  Allow NodeFlow to access your camera?   │
├──────────────────────────────────────────┤
│  [Don't allow]     [Allow]               │
└──────────────────────────────────────────┘
```

**What's happening?**
- Android 15 requires runtime permission for camera
- Your app declared this in AndroidManifest.xml

**What to do:**
- Tap **"Allow"** for Camera
- Tap **"Allow"** for Microphone when it appears

---

### Scenario 3: "Unknown App" Warning

```
┌──────────────────────────────────────────┐
│  Allow NodeFlow to install unknown apps? │
├──────────────────────────────────────────┤
│  Settings > Apps > Allow from             │
│  this source                              │
│                                           │
│  [Cancel]     [Go to Settings]            │
└──────────────────────────────────────────┘
```

**What's happening?**
- Some phones require permission to install APKs from sources other than Play Store
- This appears if you install via browser download

**What to do:**
1. Tap **"Go to Settings"**
2. Find NodeFlow in the list
3. Toggle **"Allow installation of apps from unknown sources"**
4. Return to your browser and retry install

---

## 🛠️ Installation Methods

### Method 1: USB Cable (Recommended)

```bash
# Prerequisites:
# 1. Connect E7500 phone to PC via USB
# 2. Enable "USB Debugging" in Developer Options
# 3. Open PowerShell in NodeFlow project root

cd c:\Users\Nischal\Desktop\NodeFlow

# Verify phone is connected
adb devices

# Install debug APK
adb install -r android\app\build\outputs\apk\debug\app-debug.apk

# Output should show:
# Success
```

**Advantages:**
- Fastest method
- No Play Protect warnings (usually)
- Direct from PC → guaranteed fresh APK

---

### Method 2: Browser Download

1. Transfer APK file to web server (or use Google Drive)
2. On phone browser, download the APK
3. Browser will ask for permission to install
4. Handle the permission + Play Protect prompts
5. App installs to home screen

**Advantages:**
- No USB cable needed
- Works over WiFi

**Disadvantages:**
- More Play Protect popups
- Slower transfer

---

### Method 3: Sideload via File Manager

1. Transfer APK to phone via:
   - Google Drive
   - Dropbox
   - Email attachment
   - USB file transfer

2. Open Files app on phone
3. Navigate to Downloads
4. Tap the APK file
5. Handle permission + Play Protect prompts

---

## ⚠️ Common Issues & Fixes

### Issue: "App not installed"

```
┌────────────────────────────┐
│  App not installed         │
│                            │
│  The app couldn't be       │
│  installed. Try again.     │
└────────────────────────────┘
```

**Possible causes:**

| Cause | Fix |
|-------|-----|
| APK file corrupted | Rebuild: `./gradlew clean assembleDebug` |
| Insufficient storage | Free up space on phone (need ~100MB) |
| Android version mismatch | Verify minSdk 26 in build.gradle |
| Conflicting app | Uninstall previous version: `adb uninstall com.nodeflow.client` |
| Bad APK path | Verify exact path matches build output |

**Debug steps:**
```bash
# Check what's in the outputs directory
dir android\app\build\outputs\apk\debug\

# Try installing with verbose output
adb install -r -v android\app\build\outputs\apk\debug\app-debug.apk

# Check device logs
adb logcat | grep "NodeFlow"
```

---

### Issue: "App immediately crashes on launch"

```
Log output:
E/AndroidRuntime: FATAL EXCEPTION: main
    java.lang.RuntimeException: Unable to start activity...
```

**Possible causes:**

| Cause | Fix |
|-------|-----|
| Missing permission | User denied Camera/Microphone → App crashes |
| Hardware mismatch | App uses feature not available | 
| Library issue | Dependency conflict in build.gradle |
| Manifest error | Syntax error in AndroidManifest.xml |

**Debug steps:**
```bash
# Check logcat for detailed error
adb logcat | grep "NodeFlow\|Exception\|Error"

# Verify APK was built successfully
./gradlew assembleDebug

# Check for manifest errors
adb logcat | grep "Manifest"
```

---

### Issue: "Blocked by Play Protect" repeatedly

**This is NORMAL.** Play Protect doesn't recognize developer APKs.

**Permanent fix (optional):**

1. Open Play Store app
2. Tap your profile icon (top right)
3. Tap **"Manage your Google Account"** → **"Security"**
4. Scroll to **"Less secure app access"**
5. Toggle to **"On"** (⚠️ Only for testing!)
6. Return to installation

**Or temporarily disable Play Protect:**

1. Open Play Store
2. Tap menu (three lines)
3. **"Settings"** → **"Play Protect"**
4. Toggle **"Scan apps with Play Protect"** → **Off**
5. Reinstall app
6. Re-enable after testing

---

## 🔒 Why Play Protect Doesn't "Trust" You

### The Certificate Chain

```
Play Store App
  ├─ Signed with Google Play Developer Certificate
  │  └─ Google's private key (only Google has it)
  │     └─ Requires Play Store account verification
  
vs.

Your Debug APK
  ├─ Signed with Android Debug Certificate
  │  └─ Your PC's local key
  │     └─ Only recognized on YOUR device
```

**Result:** Play Protect sees your APK as "unverified" because it's not signed by Google.

**Is this a problem?** No! Your app is safe. It's just:
- Not verified by Google
- Not distributed via Play Store
- Built on your PC (only you have the key)

---

## 🚀 First Launch Checklist

After the APK is installed, before you test streaming:

### Battery Settings (CRITICAL for Android 15)

```
Settings
  └─ Apps
     └─ All apps (or App info)
        └─ NodeFlow
           └─ Battery
              └─ Battery saver mode
                 Set to: "Unrestricted" or "Optimized"
```

**Why?** Android 15 kills background apps after 30 seconds. "Unrestricted" prevents this.

---

### Permissions Verification

```
Settings
  └─ Apps
     └─ App permissions
        └─ Camera: ✓ NodeFlow
        └─ Microphone: ✓ NodeFlow
```

**If not granted:**
1. Open NodeFlow app
2. App will re-request permissions
3. Tap "Allow" when prompted

---

### Testing First Connection

1. Open NodeFlow app
2. Scan QR code from PC (or enter manually)
3. Check Log tab on PC for connection message
4. Verify video appears on PC screen
5. Verify audio plays from phone microphone

---

## 📊 Expected Performance Metrics

| Metric | Expected | Relic Hardware (E7500) |
|--------|----------|----------------------|
| **APK Size** | 5-15 MB | Depends on debug/release |
| **Install Time** | 5-10 sec | Via USB |
| **First Launch** | 2-3 sec | Debug build, JIT compiler |
| **Memory Used** | 50-100 MB | Java + camera + audio |
| **CPU Load (idle)** | 1-5% | Waiting for streams |
| **CPU Load (streaming)** | 10-25% | Encoding JPEG + PCM audio |

---

## 🆘 Emergency Troubleshooting

If nothing works, try this nuclear option:

```bash
cd c:\Users\Nischal\Desktop\NodeFlow

# Full clean rebuild
./gradlew clean build

# Uninstall old APK
adb uninstall com.nodeflow.client

# Reinstall
adb install -r android\app\build\outputs\apk\debug\app-debug.apk

# Watch logs during launch
adb logcat | grep -i nodeflow
```

---

## 📝 Installation Log Template

Record your installation attempt:

```
Date: _______________
Phone: _______________
Android Version: _______________

Installation Method: [ ] USB  [ ] Browser  [ ] Sideload

Play Protect appeared: [ ] Yes  [ ] No
  - If yes, took action: [ ] "Install anyway"  [ ] Disabled

Permissions requested:
  - Camera: [ ] Allowed  [ ] Denied
  - Microphone: [ ] Allowed  [ ] Denied

App launched: [ ] Success  [ ] Crashed  [ ] Error

Battery settings: [ ] Set to Unrestricted

First streaming test: [ ] Success  [ ] Failed

Issues encountered: _________________________________
```

---

## ✅ Success Indicators

When the installation is complete and working:

1. ✅ App icon appears on home screen
2. ✅ App launches without crashing
3. ✅ Asks for Camera + Microphone permissions
4. ✅ Can scan QR code or enter connection details
5. ✅ Connects to PC server (log shows "[Connected]")
6. ✅ Video feed appears on PC
7. ✅ Audio plays from phone microphone
8. ✅ Survives screen rotation (connection doesn't drop)

---

**Ready to install? Let me know the APK size after build and we'll verify everything is ready!** 🚀
