@echo off
REM NodeFlow USB ADB Build Script
REM This script builds the APK via USB ADB connection

set SCRIPT_DIR=%~dp0
set ANDROID_DIR=%SCRIPT_DIR%android

echo === NodeFlow USB ADB Build ===
echo.

REM Check if ADB is available
where adb >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: adb not found in PATH
    echo Please install Android platform-tools or add them to your PATH
    exit /b 1
)

echo Checking ADB devices...
adb devices
echo.

REM Build the APK
echo Building debug APK...
cd /d "%ANDROID_DIR%"
call gradlew.bat clean assembleDebug
if errorlevel 1 (
    echo BUILD FAILED
    cd /d "%SCRIPT_DIR%"
    exit /b 1
)

cd /d "%SCRIPT_DIR%"
echo BUILD SUCCESSFUL
echo.
echo APK location: %ANDROID_DIR%\app\build\outputs\apk\debug\app-debug.apk
echo.
echo For wireless ADB deployment, use: build_apk_wireless.bat ^<phone_ip^>

