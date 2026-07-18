#Requires -Version 5.1
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$py = $null
foreach ($name in @("py", "python", "python3")) {
    $c = Get-Command $name -ErrorAction SilentlyContinue
    if ($c) { $py = $c.Source; break }
}
if (-not $py) {
    $store = Join-Path $env:LOCALAPPDATA "Python\pythoncore-3.14-64\python.exe"
    if (Test-Path $store) { $py = $store }
}
if (-not $py) { throw "Python not found. Install Python 3.11+ and ensure 'python' is on PATH." }

Write-Host "Using $py"
& $py -m pip install -q -r (Join-Path $RepoRoot "requirements.txt")
& $py -m pip install -q -e $RepoRoot
Write-Host "Starting NodeFlow PC UI — click 'Start backend', then stream from the phone.`n" -ForegroundColor Cyan
& $py -m nodeflow
