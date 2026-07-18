# Android client (APK)

Java/XML/Gradle app under [`android/`](../android/). It captures **camera → JPEG** and **microphone → 44.1 kHz mono PCM16 → float32**, then sends framed payloads over **TLS** to the PC (`docs/protocol.md`, port **9843**).

## Security warning

The APK uses a **trust-all TLS configuration** so the PC **self-signed** certificate works during development. **Do not ship that to production users** without certificate pinning or a proper CA.

## Prerequisites (command-line build)

- **JDK 17+** (`JAVA_HOME`). Easiest: install [Android Studio](https://developer.android.com/studio) — it bundles **JBR**.
- **Android SDK** with **Platform API 35** and current **build-tools** (install via Studio **SDK Manager**, or `sdkmanager`).
- **adb** (Android **platform-tools**). Your `PATH` may already include `...\Android\Sdk\platform-tools`.

USB: enable **Developer options** → **USB debugging**. When `adb devices` shows **`unauthorized`**, unlock the phone and tap **Allow USB debugging**.

## Build + install with PowerShell (Windows)

From the repo root:

```powershell
.\scripts\build_install_android.ps1
```

Optional overrides:

```powershell
.\scripts\build_install_android.ps1 -SdkRoot "D:\Android\Sdk" -JavaHome "C:\Program Files\Android\Android Studio\jbr" -Adb "C:\Users\YOU\platform-tools\adb.exe"
```

This writes `android/local.properties`, runs `gradlew assembleDebug`, then `adb install -r` the debug APK.

## Build a debug APK (Android Studio only)

1. **Open** the `android` folder (`File → Open → …/NodeFlow/android`).
2. Let Gradle sync finish.
3. **Build → Build APK(s)**.  
   Output: `android/app/build/outputs/apk/debug/app-debug.apk`

Manual Gradle (from `android/`):

```bash
gradlew.bat assembleDebug
```

The repo includes `android/gradlew.bat` and the wrapper JAR targeting Gradle **8.9** (see `gradle/wrapper/gradle-wrapper.properties`).

## Release APK

Create a signing key in Studio (**Build → Generate Signed Bundle / APK**), or configure `signingConfigs` in `app/build.gradle`. Release builds use `assembleRelease`.

## On device

1. Install the APK (`adb install -r app-debug.apk` or the script above), grant **Camera** and **Microphone**.
2. On the PC, run **`.\scripts\run_pc_client.ps1`** (or `python -m nodeflow` after `pip install -e .`). Click **Start backend** and note the LAN IP shown.
3. On the phone, enter that IP (port **9843**), tap **Start streaming**.

Phone and PC must be on the **same LAN**; Windows Firewall must allow **inbound TCP 9843**.

### Verify transmission

- PC window should show preview frames when video packets arrive.
- PC speakers should play audio when mono **44100 Hz** float packets arrive (`docs/protocol.md`).
- If nothing appears, confirm TLS connects (phone status text), firewall, and that the PC IP is the Wi‑Fi address (not a VPN).
