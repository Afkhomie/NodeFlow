# Wireless ADB Setup Guide for NodeFlow

## Overview
This guide explains how to set up and use wireless ADB for deploying NodeFlow to your Android device without USB cables.

## Prerequisites
- Android device with Developer Options enabled
- Android SDK platform-tools installed
- ADB available in your system PATH
- Phone and PC on the same Wi-Fi network

## First-Time Setup (USB Required)

### 1. Enable Developer Options on Your Phone
- Go to Settings > About Phone
- Tap "Build Number" 7 times until you see "You are now a developer"
- Go back to Settings > Developer Options

### 2. Enable USB Debugging
- In Developer Options, enable "USB Debugging"
- Enable "Wireless Debugging" (if available on your Android version)

### 3. Connect via USB Cable
- Connect your phone to your PC via USB cable
- Accept the USB debugging prompt on your phone
- Verify connection: `adb devices`
- You should see your device listed as "device"

### 4. Enable Wireless ADB
Run these commands in your terminal:
```bash
adb tcpip 5555
adb connect <your-phone-ip>:5555
```

### 5. Find Your Phone's IP Address
Option 1 - Through phone settings:
- Settings > About Phone > Status > IP Address
- Settings > Wi-Fi > Tap current network > IP Address

Option 2 - Through ADB (while connected via USB):
```bash
adb shell ip addr show wlan0
```
Look for the `inet` address (e.g., `192.168.1.100`)

### 6. Test Wireless Connection
- Disconnect the USB cable
- Run: `adb devices`
- Your device should still be listed as "device"
- If not, reconnect USB and repeat step 4

## Daily Usage (Wireless Only)

Once wireless ADB is set up, you can deploy without USB:

### Using the Batch Script (Windows)
```cmd
build_apk_wireless.bat <your-phone-ip>
```

Example:
```cmd
build_apk_wireless.bat 192.168.1.100
```

### Using the PowerShell Script Directly
```powershell
.\scripts\build_install_wireless.ps1 -PhoneIp <your-phone-ip>
```

### What the Script Does
1. Connects to your phone via wireless ADB
2. Builds the debug APK using Gradle
3. Installs the APK on your device (replacing existing installation)
4. Launches the NodeFlow app automatically
5. Provides first-time setup instructions if needed

## USB Mode (Fallback)

If wireless ADB isn't working, use the USB script:
```cmd
build_apk.bat
```

This builds the APK but requires USB connection for installation.

## Troubleshooting

### "adb: not found" or "adb: command not found"
- Install Android platform-tools
- Add platform-tools to your system PATH
- Or use the full path: `C:\Users\Nischal\AndroidSDK\platform-tools\adb.exe`

### "unable to connect to <ip>:5555"
- Ensure phone and PC are on the same Wi-Fi network
- Check that Wireless Debugging is enabled in Developer Options
- Try reconnecting USB and running `adb tcpip 5555` again
- Restart ADB server: `adb kill-server && adb start-server`

### "no devices found" or "unauthorized"
- Unlock your phone and accept the USB debugging prompt
- Check USB debugging is enabled in Developer Options
- Try different USB port or cable
- Revoke USB debugging authorizations in Developer Options and reconnect

### Build fails with "SDK not found"
- The script should auto-detect your Android SDK
- If it fails, set environment variable: `ANDROID_SDK_ROOT=C:\Users\Nischal\AndroidSDK`
- Or pass it explicitly: `-SdkRoot "C:\Users\Nischal\AndroidSDK"`

### Build fails with "JDK not found"
- Install JDK 17+ (Eclipse Adoptium Temurin recommended)
- Set environment variable: `JAVA_HOME=C:\Program Files\Eclipse Adoptium\jdk-17.0.18.8-hotspot`
- Or use Android Studio's bundled JBR (auto-detected by script)

## Advanced Options

### Skip Build (Install Existing APK)
```powershell
.\scripts\build_install_wireless.ps1 -PhoneIp <ip> -SkipBuild
```

### Custom Package/Activity
```powershell
.\scripts\build_install_wireless.ps1 -PhoneIp <ip> -AppPackage "com.example.app" -MainActivity ".MainActivity"
```

### Explicit SDK/Java Paths
```powershell
.\scripts\build_install_wireless.ps1 -PhoneIp <ip> -SdkRoot "C:\Android\Sdk" -JavaHome "C:\Java\jdk-17"
```

## Network Considerations

- Phone and PC must be on the same local network
- Some corporate networks block device-to-device communication
- If using VPN, ensure it allows LAN access
- 5GHz Wi-Fi generally provides better performance than 2.4GHz

## Security Notes

- Wireless ADB works only on local networks (not over internet)
- Keep your phone's wireless debugging disabled when not in use
- Consider using a firewall to restrict ADB ports
- Revoke authorizations periodically in Developer Options

## Performance Tips

- For faster builds, use Gradle daemon (enabled by default)
- Clear Gradle cache if builds become slow: `gradlew clean`
- Consider using an SSD for the project directory
- Close unnecessary apps on your phone during installation

## Related Files

- `build_apk_wireless.bat` - Main wireless deployment script (Windows)
- `build_apk.bat` - USB deployment script (Windows)
- `scripts/build_install_wireless.ps1` - PowerShell implementation
- `android/local.properties` - Android SDK configuration (auto-generated)

## Additional Resources

- [Android Wireless Debugging Documentation](https://developer.android.com/studio/command-line/adb#wireless)
- [ADB Documentation](https://developer.android.com/studio/command-line/adb)
- [NodeFlow PRD](../NodeFlow_PRD.md) - Project requirements document
