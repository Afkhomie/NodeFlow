#Requires -Version 5.1
<#
.SYNOPSIS
  Build NodeFlow debug APK and install via adb.

.PARAMETER SdkRoot
  Android SDK root (contains platforms/, build-tools/). Falls back to ANDROID_SDK_ROOT / ANDROID_HOME / %LOCALAPPDATA%\Android\Sdk

.PARAMETER JavaHome
  JDK 17+ (JAVA_HOME). Falls back to Android Studio JBR if present.

.PARAMETER Adb
  Path to adb.exe (default: adb from PATH, else .\platform-tools\adb.exe under user profile)
#>
param(
    [string]$SdkRoot = "",
    [string]$JavaHome = "",
    [string]$Adb = ""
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

& $adbExe devices
$devices = & $adbExe devices | Select-Object -Skip 1 | Where-Object { $_ -match '\tdevice$' }
if (-not $devices) {
    Write-Host "`nNo device in 'device' state. If you see 'unauthorized', unlock the phone and accept USB debugging (RSA)." -ForegroundColor Yellow
    exit 2
}

Push-Location $AndroidDir
try {
    & .\gradlew.bat --no-daemon assembleDebug
    if ($LASTEXITCODE -ne 0) { throw "Gradle assembleDebug failed ($LASTEXITCODE)" }
} finally {
    Pop-Location
}

$apk = Join-Path $AndroidDir "app\build\outputs\apk\debug\app-debug.apk"
if (-not (Test-Path $apk)) { throw "APK missing: $apk" }

Write-Host "Installing $apk ..."
& $adbExe install -r $apk
if ($LASTEXITCODE -ne 0) { throw "adb install failed ($LASTEXITCODE)" }

Write-Host "Done. Open 'NodeFlow Client' on the phone, enter PC LAN IP, tap Start streaming." -ForegroundColor Green
