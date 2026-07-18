# USB Bridge Test Script

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "USB Bridge Test for NodeFlow" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Start PC Server
Write-Host "`n[1/3] Starting PC server on 127.0.0.1:9843..." -ForegroundColor Yellow
$pythonCode = @'
from src.nodeflow.phase1_tcp import Phase1TcpServer
import time

server = Phase1TcpServer(port=9843, pairing_code='unused')
server.start()
print('SERVER READY')
time.sleep(12)
server.stop()
print('SERVER STOPPED')
'@

$job = Start-Job -ScriptBlock { 
    cd 'C:\Users\Nischal\Desktop\NodeFlow'
    python -c $args[0]
} -ArgumentList $pythonCode

Start-Sleep -Seconds 2

# Check if server is ready
Write-Host "[2/3] Waiting for app launch..." -ForegroundColor Yellow
adb logcat -c | Out-Null
adb shell am start -n com.nodeflow.client/.MainActivity | Out-Null
Start-Sleep -Seconds 8

# Capture logs
Write-Host "`n[3/3] Checking test results from logcat..." -ForegroundColor Yellow
$logs = adb logcat -d 2>&1 | Select-String "NodeFlow-Test"
if ($logs.Count -gt 0) {
    Write-Host "`n✅ TEST LOGS DETECTED:" -ForegroundColor Green
    $logs | Select-Object -First 30 | ForEach-Object { Write-Host $_ }
} else {
    Write-Host "`n⚠️  No test logs found" -ForegroundColor Yellow
    Write-Host "Showing all recent logcat entries..." -ForegroundColor Yellow
    adb logcat -d 2>&1 | Select-Object -Last 20
}

# Wait for server job
Write-Host "`n[WAITING] Server shutting down..." -ForegroundColor Yellow
$serverOutput = Receive-Job -Job $job -Wait
Write-Host $serverOutput

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "USB Bridge Test Complete" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
