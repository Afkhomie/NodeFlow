@echo off
REM NodeFlow Wireless ADB Build Script
REM This script automates the complete wireless ADB workflow for Android deployment

set SCRIPT_DIR=%~dp0
set POWERSHELL_SCRIPT=%SCRIPT_DIR%scripts\build_install_wireless.ps1

REM Check if phone IP is provided
if "%1"=="" (
    echo Usage: build_apk_wireless.bat ^<phone_ip^>
    echo Example: build_apk_wireless.bat 192.168.1.100
    echo.
    echo For USB mode (no wireless), use build_apk.bat instead
    echo.
    echo First-time wireless ADB setup:
    echo 1. Enable Developer Options on your phone
    echo 2. Enable USB Debugging in Developer Options  
    echo 3. Connect phone via USB cable
    echo 4. Run: adb tcpip 5555
    echo 5. Run: adb connect ^<phone_ip^>:5555
    echo 6. Disconnect USB cable - you can now use wireless!
    echo.
    echo To find your phone's IP address:
    echo - Settings ^> About Phone ^> Status (varies by device)
    echo - Or run: adb shell ip addr show wlan0
    exit /b 1
)

powershell.exe -ExecutionPolicy Bypass -File "%POWERSHELL_SCRIPT%" -PhoneIp %1

if %ERRORLEVEL% NEQ 0 (
    echo Build failed with error code %ERRORLEVEL%
    exit /b %ERRORLEVEL%
)

echo.
echo Build completed successfully!
