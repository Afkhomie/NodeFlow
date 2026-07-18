# Wireless ADB Setup Guide

## Overview
Wireless ADB allows you to build and install NodeFlow to your phone without a USB cable after initial one-time pairing.

## Initial Setup (One-Time, USB Required)

1. **Enable Developer Options on Phone:**
   - Go to Settings → About Phone
   - Tap "Build Number" 7 times to enable Developer Options
   - Go back to Settings → Developer Options

2. **Enable USB Debugging:**
   - In Developer Options, enable "USB Debugging"
   - Connect phone to PC via USB
   - Accept the RSA debugging prompt on phone

3. **Enable Wireless Debugging:**
   - In Developer Options, enable "Wireless Debugging"
   - Tap "Wireless Debugging" and note your phone's IP address

4. **Set Up Wireless ADB Port:**
   ```powershell
   # With phone connected via USB
   adb tcpip 5555
   adb connect <phone-ip>:5555
   ```
   Replace `<phone-ip>` with your phone's IP address (e.g., `192.168.1.100`)

5. **Verify Wireless Connection:**
   ```powershell
   adb devices
   ```
   You should see your device listed with `device` status

6. **Disconnect USB (Optional):**
   Once wireless is working, you can disconnect the USB cable

## Day-to-Day Workflow (Wireless Only)

After initial setup, use the wireless build script:

```powershell
# Single command to build, install, and launch
.\scripts\build_install_wireless.ps1 -PhoneIp <phone-ip>
```

This will:
1. Connect to your phone wirelessly
2. Build the debug APK
3. Install it on your phone
4. Launch the NodeFlow app automatically

## Troubleshooting

**Connection Failed:**
- Ensure phone and PC are on same Wi-Fi network
- Check that Wireless Debugging is still enabled on phone
- Try reconnecting: `adb connect <phone-ip>:5555`

**Device Unauthorized:**
- Unlock phone and check for debugging authorization prompt
- Revoke USB debugging authorizations in Developer Options and try again

**Wi-Fi Sleep Issues:**
- In Developer Options, enable "Stay awake" to prevent phone from sleeping while charging
- Or disable Wi-Fi sleep in phone's Wi-Fi settings

**IP Address Changed:**
- If your phone's IP changes, repeat step 4 with the new IP
- Consider setting a static IP for your phone in router settings

## Fall Back to USB

If wireless isn't working, use the original USB script:

```powershell
.\scripts\build_install_android.ps1
```

## Phone IP Quick Check

On your phone:
- Settings → About Phone → Status → IP address
- Or: Settings → Wi-Fi → Tap current network → IP address
