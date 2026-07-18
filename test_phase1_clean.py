#!/usr/bin/env python3
"""Test Phase 1 with clean server - expects ACK not REJECT."""

import subprocess
import time
import sys

print("=" * 60)
print("PHASE 1 TRANSPORT TEST (Pure ACK, No Validation)")
print("=" * 60)

# Step 1: Ensure reverse port forward
print("\n[1/5] Setting up USB bridge...")
result = subprocess.run(["adb", "reverse", "tcp:9843", "tcp:9843"], capture_output=True, text=True)
if result.returncode == 0:
    print("✅ USB bridge ready")
else:
    print(f"⚠️  {result.stderr}")

# Step 2: Clear device logs
print("\n[2/5] Clearing device logs...")
subprocess.run(["adb", "logcat", "-c"], capture_output=True)

# Step 3: Start PC server (Python)
print("\n[3/5] Starting PC server...")
server_code = """
from src.nodeflow.phase1_tcp import Phase1TcpServer
import time

server = Phase1TcpServer(port=9843, pairing_code='unused', log_fn=print)
server.start()
print('SERVER READY')
time.sleep(12)
server.stop()
"""

import subprocess
import threading

def run_server():
    subprocess.run([sys.executable, "-c", server_code], cwd="c:\\Users\\Nischal\\Desktop\\NodeFlow")

server_thread = threading.Thread(target=run_server, daemon=True)
server_thread.start()
time.sleep(2)
print("✅ Server started")

# Step 4: Launch app
print("\n[4/5] Launching test app...")
subprocess.run(["adb", "shell", "am", "start", "-n", "com.nodeflow.client/.MainActivity"], capture_output=True)
print("✅ App launched")

# Step 5: Capture and display results
print("\n[5/5] Collecting test results...")
time.sleep(6)

result = subprocess.run(["adb", "logcat", "-d"], capture_output=True, text=True)
lines = result.stdout.split('\n')

test_logs = [l for l in lines if 'NodeFlow-Test' in l]
print(f"\n=== TEST RESULTS ({len(test_logs)} lines) ===")

ack_count = 0
reject_count = 0
success_count = 0
fail_count = 0

for log in test_logs[-30:]:  # Show last 30 lines
    print(log)
    if "[ACK_SENT]" in log:
        ack_count += 1
    if "REJECT" in log:
        reject_count += 1
    if "10 SUCCESS" in log:
        success_count += 1
    if "FAIL" in log and "SUCCESS" not in log:
        fail_count += 1

print("\n=== SUMMARY ===")
print(f"ACK responses: {ack_count}")
print(f"REJECT responses: {reject_count}")
print(f"Test passed: {'YES ✅' if success_count > 0 and reject_count == 0 else 'NO ❌'}")

if reject_count == 0 and ack_count > 0:
    print("\n🎉 PHASE 1 CLEAN - Transport layer works, no validation!")
else:
    print("\n⚠️  Still seeing REJECT - server may need rebuild")
