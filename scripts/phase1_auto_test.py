#!/usr/bin/env python3
"""
Automated Phase 1 Testing Framework

Tests Phase 1 requirements that can be automated:
- Build verification
- Installation verification
- Basic connectivity testing
- Crash detection
- Memory leak monitoring

Requires manual verification for:
- Video quality assessment
- Audio quality assessment
- Subjective latency evaluation
- Real-world resilience scenarios
"""

import subprocess
import time
import sys
import json
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple

class Phase1Tester:
    def __init__(self):
        self.results = {
            "build": False,
            "install": False,
            "connectivity": False,
            "no_crashes": False,
            "memory_stable": False,
            "automated_pass": False
        }
        self.test_log = []
        self.iteration = 0
        
    def log(self, message: str):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}"
        print(log_entry)
        self.test_log.append(log_entry)
        
    def check_device_connected(self) -> bool:
        """Check if Android device is connected via ADB."""
        try:
            result = subprocess.run(
                ["adb", "devices"],
                capture_output=True,
                text=True,
                timeout=10
            )
            devices = result.stdout.strip().split('\n')[1:]
            return any('\tdevice' in device for device in devices)
        except Exception as e:
            self.log(f"ADB check failed: {e}")
            return False
            
    def build_android_apk(self) -> bool:
        """Build the Android APK."""
        self.log("Building Android APK...")
        try:
            result = subprocess.run(
                ["gradlew.bat", "--no-daemon", "assembleDebug"],
                cwd="C:\\Users\\Nischal\\Desktop\\NodeFlow\\android",
                capture_output=True,
                text=True,
                timeout=300
            )
            if result.returncode == 0:
                self.log("✅ APK build successful")
                return True
            else:
                self.log(f"❌ APK build failed: {result.stderr}")
                return False
        except Exception as e:
            self.log(f"❌ Build exception: {e}")
            return False
            
    def install_apk(self) -> bool:
        """Install APK on device."""
        self.log("Installing APK on device...")
        try:
            apk_path = "C:\\Users\\Nischal\\Desktop\\NodeFlow\\android\\app\\build\\outputs\\apk\\debug\\app-debug.apk"
            result = subprocess.run(
                ["adb", "install", "-r", apk_path],
                capture_output=True,
                text=True,
                timeout=60
            )
            if result.returncode == 0:
                self.log("✅ APK installation successful")
                return True
            else:
                self.log(f"❌ APK installation failed: {result.stderr}")
                return False
        except Exception as e:
            self.log(f"❌ Installation exception: {e}")
            return False
            
    def launch_app(self) -> bool:
        """Launch NodeFlow app on device."""
        self.log("Launching NodeFlow app...")
        try:
            result = subprocess.run(
                ["adb", "shell", "am", "start", "-n", "com.nodeflow.client/.MainActivity"],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode == 0:
                self.log("✅ App launched successfully")
                time.sleep(2)  # Wait for app to initialize
                return True
            else:
                self.log(f"❌ App launch failed: {result.stderr}")
                return False
        except Exception as e:
            self.log(f"❌ Launch exception: {e}")
            return False
            
    def start_pc_server(self) -> subprocess.Popen:
        """Start the PC server in background."""
        self.log("Starting PC server...")
        try:
            proc = subprocess.Popen(
                [sys.executable, "-m", "nodeflow"],
                cwd="C:\\Users\\Nischal\\Desktop\\NodeFlow",
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            time.sleep(3)  # Wait for server to start
            self.log("✅ PC server started")
            return proc
        except Exception as e:
            self.log(f"❌ Server start failed: {e}")
            return None
            
    def test_connectivity(self) -> bool:
        """Test basic connectivity between app and server."""
        self.log("Testing basic connectivity...")
        
        try:
            # Clear logcat
            subprocess.run(["adb", "logcat", "-c"], capture_output=True, timeout=10)
            
            # Wait for connection attempt
            time.sleep(5)
            
            # Check for connection logs
            result = subprocess.run(
                ["adb", "logcat", "-d", "-s", "NodeFlow:V"],
                capture_output=True,
                text=True,
                timeout=20
            )
            
            logs = result.stdout
            connection_attempts = len(re.findall(r'connect|pair|handshake', logs, re.IGNORECASE))
            
            if connection_attempts > 0:
                self.log(f"✅ Connectivity test passed - {connection_attempts} connection attempts detected")
                return True
            else:
                self.log("❌ Connectivity test failed - no connection attempts detected")
                return False
        except Exception as e:
            self.log(f"❌ Connectivity test exception: {e}")
            return False
            
    def test_no_crashes(self) -> bool:
        """Test that app doesn't crash during basic operation."""
        self.log("Testing for crashes...")
        
        try:
            result = subprocess.run(
                ["adb", "logcat", "-d", "-s", "AndroidRuntime:E", "NodeFlow:E"],
                capture_output=True,
                text=True,
                timeout=20
            )
            
            crash_count = len(re.findall(r'FATAL|CRASH|Exception', result.stdout))
            
            if crash_count == 0:
                self.log("✅ No crashes detected")
                return True
            else:
                self.log(f"❌ {crash_count} crashes detected")
                return False
        except Exception as e:
            self.log(f"❌ Crash test exception: {e}")
            return False
            
    def test_memory_stability(self) -> bool:
        """Test for memory leaks during short operation."""
        self.log("Testing memory stability (2-minute monitoring)...")
        
        try:
            test_duration = 120  # 2 minutes
            start_time = time.time()
            
            memory_warnings = 0
            
            while time.time() - start_time < test_duration:
                # Check for memory issues
                result = subprocess.run(
                    ["adb", "logcat", "-d", "-s", "NodeFlow:V"],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                
                current_warnings = len(re.findall(r'OutOfMemory|memory.*leak|gc.*for allocating', result.stdout, re.IGNORECASE))
                if current_warnings > memory_warnings:
                    memory_warnings = current_warnings
                    self.log(f"⚠️ Memory warning detected at {time.time() - start_time:.0f}s")
                
                time.sleep(20)  # Check every 20 seconds
            
            if memory_warnings == 0:
                self.log("✅ Memory stability test passed - no memory leaks detected")
                return True
            else:
                self.log(f"❌ Memory stability test failed - {memory_warnings} memory warnings")
                return False
                
        except Exception as e:
            self.log(f"❌ Memory stability test exception: {e}")
            return False
            
    def cleanup(self, server_proc: subprocess.Popen):
        """Clean up processes."""
        self.log("Cleaning up...")
        if server_proc:
            server_proc.terminate()
            try:
                server_proc.wait(timeout=5)
            except:
                server_proc.kill()
        
        # Stop app
        subprocess.run(
            ["adb", "shell", "am", "force-stop", "com.nodeflow.client"],
            capture_output=True,
            timeout=10
        )
        
    def run_iteration(self) -> bool:
        """Run a single test iteration."""
        self.iteration += 1
        self.log(f"=== Starting Iteration {self.iteration} ===")
        
        # Check device
        if not self.check_device_connected():
            self.log("❌ No device connected - skipping iteration")
            return False
            
        # Build and install
        if not self.build_android_apk():
            return False
            
        if not self.install_apk():
            return False
            
        if not self.launch_app():
            return False
            
        # Start server
        server_proc = self.start_pc_server()
        if not server_proc:
            return False
            
        try:
            # Run automated tests
            self.results["build"] = True  # Already passed if we got here
            self.results["install"] = True  # Already passed if we got here
            self.results["connectivity"] = self.test_connectivity()
            self.results["no_crashes"] = self.test_no_crashes()
            self.results["memory_stable"] = self.test_memory_stability()
            
            # Check overall pass
            self.results["automated_pass"] = all(self.results.values())
            
            if self.results["automated_pass"]:
                self.log("🎉 ALL AUTOMATED TESTS PASSED!")
                self.log("NOTE: Manual verification still required for:")
                self.log("- Video quality and latency assessment")
                self.log("- Audio quality and sample rate verification")
                self.log("- Real-world resilience testing")
                self.log("- 30+ minute stability session")
            else:
                self.log(f"⚠️ Tests failed: {self.results}")
                
            return self.results["automated_pass"]
            
        finally:
            self.cleanup(server_proc)
            
    def save_results(self):
        """Save test results to file."""
        results_file = Path("phase1_test_results.json")
        with open(results_file, 'w') as f:
            json.dump({
                "iteration": self.iteration,
                "results": self.results,
                "log": self.test_log[-50:]  # Last 50 log entries
            }, f, indent=2)
        self.log(f"Results saved to {results_file}")
        
    def run_feedback_loop(self, max_iterations: int = 10):
        """Run automated feedback loop until tests pass or max iterations reached."""
        self.log("=== Starting Phase 1 Automated Test Loop ===")
        
        for i in range(max_iterations):
            if self.run_iteration():
                self.log("✅ Phase 1 complete - all tests passed!")
                self.save_results()
                return True
            else:
                self.log(f"⚠️ Iteration {i+1} failed - waiting before retry...")
                time.sleep(60)  # Wait 1 minute before retry
                
        self.log(f"❌ Failed after {max_iterations} iterations")
        self.save_results()
        return False

if __name__ == "__main__":
    tester = Phase1Tester()
    success = tester.run_feedback_loop(max_iterations=5)
    sys.exit(0 if success else 1)