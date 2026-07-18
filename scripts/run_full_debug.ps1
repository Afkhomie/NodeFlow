#Requires -Version 5.1
<#
.SYNOPSIS
  Full NodeFlow debug loop: build APK, install, set adb reverse, launch app, and tail logs.

.PARAMETER SdkRoot
  Android SDK root for local installs.

.PARAMETER JavaHome
  JDK 17+ for Gradle.

.PARAMETER Adb
  Path to adb.exe.
#>
param(
    [string]$SdkRoot = "",
    [string]$JavaHome = "",
    [string]$Adb = ""
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$AndroidDir = Join-Path $RepoRoot "android"
$BuildInstall = Join-Path $PSScriptRoot "build_install_android.ps1"

& $BuildInstall -SdkRoot $SdkRoot -JavaHome $JavaHome -Adb $Adb
if ($LASTEXITCODE -ne 0) { throw "build_install_android.ps1 failed ($LASTEXITCODE)" }

$adbExe = $Adb
if (-not $adbExe) {
    $cmd = Get-Command adb -ErrorAction SilentlyContinue
    if ($cmd) { $adbExe = $cmd.Source }
}
if (-not $adbExe) { throw "adb.exe not found on PATH. Pass -Adb or install platform-tools." }

& $adbExe reverse tcp:9843 tcp:9843

Write-Host "Launching app..."
& $adbExe shell monkey -p com.nodeflow.client 1

Write-Host "Tailing NodeFlow logs. Press Ctrl+C to stop." -ForegroundColor Cyan
& $adbExe logcat | Select-String -Pattern 'NodeFlow|com\.nodeflow\.client'