#Requires -Version 5.1
<#
.SYNOPSIS
  Build NodeFlow debug APK and install via wireless ADB.

.DESCRIPTION
  This script supports wireless ADB for day-to-day development after initial
  Wi-Fi debugging pairing. For first-time setup, connect via USB and run:
  adb tcpip 5555
  adb connect <phone-ip>:5555

  After that, you can use this script without USB cable.

.PARAMETER PhoneIp
  Phone IP address for wireless ADB connection (required for wireless mode)

.PARAMETER SdkRoot
  Android SDK root (contains platforms/, build-tools/). Falls back to ANDROID_SDK_ROOT / ANDROID_HOME / %LOCALAPPDATA%\Android\Sdk

.PARAMETER JavaHome
  JDK 17+ (JAVA_HOME). Falls back to Android Studio JBR if present.

.PARAMETER Adb
  Path to adb.exe (default: adb from PATH, else .\platform-tools\adb.exe under user profile)

.PARAMETER SkipBuild
  Skip the build step and just install the existing APK

.PARAMETER AppPackage
  Package name (default: com.nodeflow.client)

.PARAMETER MainActivity
  Main activity name (default: .MainActivity)
#>
param(
    [string]$PhoneIp = "",
    [string]$SdkRoot = "",
    [string]$JavaHome = "",
    [string]$Adb = "",
    [switch]$SkipBuild = $false,
    [string]$AppPackage = "com.nodeflow.client",
    [string]$MainActivity = ".MainActivity"
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$AndroidDir = Join-Path $RepoRoot "android"

function Resolve-Adb {
    if ($Adb -and (Test-Path $Adb)) { return $Adb }
    $cmd = Get-Command adb -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $p = Join-Path $env:USERPROFILE "platform-tools\adb.exe"
    if (Test-Path $p) { return $p }
    throw "adb.exe not found. Install platform-tools or pass -Adb path."
}

function Resolve-SdkRoot {
    param([string]$Explicit)
    $localProps = Join-Path $AndroidDir "local.properties"
    $localSdk = $null
    if (Test-Path $localProps) {
        $match = Select-String -Path $localProps -Pattern '^sdk\.dir=(.+)$' | Select-Object -First 1
        if ($match) {
            $localSdk = $match.Matches[0].Groups[1].Value.Trim() -replace '/', '\\'
        }
    }
    foreach ($c in @($Explicit, $localSdk, $env:ANDROID_SDK_ROOT, $env:ANDROID_HOME, (Join-Path $env:LOCALAPPDATA "Android\Sdk"))) {
        if ($c -and (Test-Path (Join-Path $c "platform-tools\adb.exe"))) { return $c }
        if ($c -and (Test-Path (Join-Path $c "platforms"))) { return $c }
    }
    throw "Android SDK not found. Install Android Studio (SDK) or set ANDROID_SDK_ROOT to your SDK path."
}

function Resolve-JavaHome {
    param([string]$Explicit)
    if ($Explicit -and (Test-Path (Join-Path $Explicit "bin\java.exe"))) { return $Explicit }
    if ($env:JAVA_HOME -and (Test-Path (Join-Path $env:JAVA_HOME "bin\java.exe"))) { return $env:JAVA_HOME }
    $studioJbr = Join-Path ${env:ProgramFiles} "Android\Android Studio\jbr"
    if (Test-Path (Join-Path $studioJbr "bin\java.exe")) { return $studioJbr }
    $studioJbrX86 = Join-Path ${env:ProgramFiles(x86)} "Android\Android Studio\jbr"
    if (Test-Path (Join-Path $studioJbrX86 "bin\java.exe")) { return $studioJbrX86 }
    throw "JDK not found. Install Temurin/OpenJDK 17+ and set JAVA_HOME, or install Android Studio (bundled JBR)."
}

$sdk = Resolve-SdkRoot $SdkRoot
$java = Resolve-JavaHome $JavaHome
$adbExe = Resolve-Adb

$env:JAVA_HOME = $java
$env:ANDROID_SDK_ROOT = $sdk
$env:ANDROID_HOME = $sdk

$sdkProp = "sdk.dir=" + ($sdk -replace '\\', '/')
Set-Content -Path (Join-Path $AndroidDir "local.properties") -Value $sdkProp -Encoding ASCII

Write-Host "JAVA_HOME=$java"
Write-Host "SDK=$sdk"
Write-Host "ADB=$adbExe"

# Wireless ADB mode
if ($PhoneIp) {
    Write-Host "`n=== Wireless ADB Mode ===" -ForegroundColor Cyan
    Write-Host "Connecting to phone at $PhoneIp`:5555..."
    
    & $adbExe connect "$PhoneIp`:5555"
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Failed to connect to $PhoneIp`:5555. Make sure:" -ForegroundColor Red
        Write-Host "  1. Phone and PC are on same Wi-Fi network"
        Write-Host "  2. Phone has Wi-Fi debugging enabled (Developer Options)"
        Write-Host "  3. You've run 'adb tcpip 5555' once over USB first"
        exit 1
    }
    
    $devices = & $adbExe devices | Select-Object -Skip 1 | Where-Object { $_ -match '\tdevice$' }
    if (-not $devices) {
        Write-Host "No device in 'device' state after wireless connection." -ForegroundColor Red
        exit 2
    }
    
    Write-Host "Wireless ADB connected successfully!" -ForegroundColor Green
} else {
    Write-Host "`n=== USB ADB Mode ===" -ForegroundColor Cyan
    Write-Host "No PhoneIp provided, using USB connection."
    Write-Host "For wireless mode, run: .\scripts\build_install_wireless.ps1 -PhoneIp <phone-ip>`n"
    
    & $adbExe devices
    $devices = & $adbExe devices | Select-Object -Skip 1 | Where-Object { $_ -match '\tdevice$' }
    if (-not $devices) {
        Write-Host "No device in 'device' state. If you see 'unauthorized', unlock the phone and accept USB debugging (RSA)." -ForegroundColor Yellow
        exit 2
    }
}

Push-Location $AndroidDir
try {
    if (-not $SkipBuild) {
        Write-Host "`nBuilding debug APK..."
        & .\gradlew.bat --no-daemon assembleDebug
        if ($LASTEXITCODE -ne 0) { throw "Gradle assembleDebug failed ($LASTEXITCODE)" }
    } else {
        Write-Host "`nSkipping build step (using existing APK)..."
    }
} finally {
    Pop-Location
}

$apk = Join-Path $AndroidDir "app\build\outputs\apk\debug\app-debug.apk"
if (-not (Test-Path $apk)) { throw "APK missing: $apk" }

Write-Host "`nInstalling $apk ..."
& $adbExe install -r $apk
if ($LASTEXITCODE -ne 0) { throw "adb install failed ($LASTEXITCODE)" }

Write-Host "`nLaunching NodeFlow Client..."
& $adbExe shell am start -n "$AppPackage/$MainActivity"
if ($LASTEXITCODE -ne 0) { 
    Write-Host "Warning: Failed to auto-launch app. Launch it manually on the phone." -ForegroundColor Yellow
} else {
    Write-Host "App launched successfully!" -ForegroundColor Green
}

Write-Host "`n=== Build Complete ===" -ForegroundColor Green
Write-Host "NodeFlow Client is ready on your phone."

# First-time setup instructions
if ($PhoneIp) {
    Write-Host "`n=== First-Time Wireless ADB Setup ===" -ForegroundColor Cyan
    Write-Host "If this is your first time using wireless ADB:"
    Write-Host "1. Enable Developer Options on your phone"
    Write-Host "2. Enable USB Debugging in Developer Options"
    Write-Host "3. Connect phone via USB cable"
    Write-Host "4. Run: adb tcpip 5555"
    Write-Host "5. Run: adb connect $PhoneIp`:5555"
    Write-Host "6. Disconnect USB cable - you can now use wireless!"
    Write-Host "`nTo find your phone's IP address:"
    Write-Host "- Settings > About Phone > Status (varies by device)"
    Write-Host "- Or run: adb shell ip addr show wlan0"
    Write-Host "`nFor subsequent builds, just run this script with -PhoneIp $PhoneIp" -ForegroundColor Yellow
}
