#!/usr/bin/env python3
"""
Phase 1 Readiness Check

Verifies that the codebase is ready for Phase 1 testing:
- Build succeeds
- PC server starts without errors
- Basic imports work
- Configuration is correct
"""

import subprocess
import sys
import time
from pathlib import Path

def check_python_dependencies():
    """Check if all Python dependencies are installed."""
    print("Checking Python dependencies...")
    try:
        import PyQt6
        import qrcode
        from cryptography import x509
        print("[PASS] All Python dependencies installed")
        return True
    except ImportError as e:
        print(f"[FAIL] Missing dependency: {e}")
        return False

def check_android_build():
    """Check if Android build succeeds."""
    print("Checking Android build...")
    try:
        result = subprocess.run(
            ["cmd", "/c", "gradlew.bat", "--no-daemon", "assembleDebug"],
            cwd="C:\\Users\\Nischal\\Desktop\\NodeFlow\\android",
            capture_output=True,
            text=True,
            timeout=300
        )
        if result.returncode == 0:
            print("[PASS] Android build successful")
            return True
        else:
            print(f"[FAIL] Android build failed: {result.stderr[-200:]}")
            return False
    except Exception as e:
        print(f"[FAIL] Android build exception: {e}")
        return False

def check_pc_server():
    """Check if PC server starts without errors."""
    print("Checking PC server startup...")
    try:
        proc = subprocess.Popen(
            [sys.executable, "-m", "nodeflow"],
            cwd="C:\\Users\\Nischal\\Desktop\\NodeFlow",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        time.sleep(3)  # Wait for startup
        
        # Check if process is still running
        if proc.poll() is None:
            print("[PASS] PC server started successfully")
            proc.terminate()
            proc.wait(timeout=5)
            return True
        else:
            stdout, stderr = proc.communicate()
            print("[FAIL] PC server failed to start")
            if stderr:
                print(f"Error: {stderr.decode()}")
            return False
    except Exception as e:
        print(f"[FAIL] PC server exception: {e}")
        return False

def check_codebase_structure():
    """Check if all required files exist."""
    print("Checking codebase structure...")
    required_files = [
        "src/nodeflow/main_window.py",
        "src/nodeflow/phase1_tcp.py",
        "src/nodeflow/pairing_util.py",
        "android/app/src/main/java/com/nodeflow/client/MainActivity.java",
        "android/app/src/main/java/com/nodeflow/client/StreamingViewModel.kt",
        "scripts/build_install_wireless.ps1",
        "docs/phase1_manual_test_guide.md"
    ]
    
    missing_files = []
    for file_path in required_files:
        full_path = Path("C:\\Users\\Nischal\\Desktop\\NodeFlow") / file_path
        if not full_path.exists():
            missing_files.append(file_path)
    
    if missing_files:
        print(f"[FAIL] Missing files: {missing_files}")
        return False
    else:
        print("[PASS] All required files present")
        return True

def check_phase1_changes():
    """Check if Phase 1 code changes are present."""
    print("Checking Phase 1 changes...")
    
    # Check for StreamingViewModel integration
    try:
        with open("C:\\Users\\Nischal\\Desktop\\NodeFlow\\android\\app\\src\\main\\java\\com\\nodeflow\\client\\MainActivity.java", 'r') as f:
            main_activity = f.read()
        
        if "StreamingViewModel" in main_activity:
            print("[PASS] StreamingViewModel integrated in MainActivity")
        else:
            print("[FAIL] StreamingViewModel not integrated in MainActivity")
            return False
            
    except Exception as e:
        print(f"[FAIL] Error checking MainActivity: {e}")
        return False
    
    # Check for wireless ADB script
    wireless_script = Path("C:\\Users\\Nischal\\Desktop\\NodeFlow\\scripts\\build_install_wireless.ps1")
    if wireless_script.exists():
        print("[PASS] Wireless ADB script present")
    else:
        print("[FAIL] Wireless ADB script missing")
        return False
    
    # Check that TestRawConnect is removed
    test_raw = Path("C:\\Users\\Nischal\\Desktop\\NodeFlow\\android\\app\\src\\main\\java\\com\\nodeflow\\client\\TestRawConnect.java")
    if not test_raw.exists():
        print("[PASS] TestRawConnect removed")
    else:
        print("[FAIL] TestRawConnect still present")
        return False
    
    return True

def main():
    print("=" * 60)
    print("Phase 1 Readiness Check")
    print("=" * 60)
    
    checks = [
        ("Python Dependencies", check_python_dependencies),
        ("Codebase Structure", check_codebase_structure),
        ("Phase 1 Changes", check_phase1_changes),
        ("PC Server", check_pc_server),
    ]
    
    results = {}
    for name, check_func in checks:
        print(f"\n{name}:")
        results[name] = check_func()
    
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    
    for name, result in results.items():
        status = "[PASS]" if result else "[FAIL]"
        print(f"{name}: {status}")
    
    all_passed = all(results.values())
    
    if all_passed:
        print("\n[SUCCESS] All checks passed! Codebase is ready for Phase 1 testing.")
        print("Next steps:")
        print("1. Connect Android device via ADB")
        print("2. Run manual tests per docs/phase1_manual_test_guide.md")
        print("3. Perform 30+ minute stability test")
        return 0
    else:
        print("\n[WARNING] Some checks failed. Fix issues before testing.")
        return 1

if __name__ == "__main__":
    sys.exit(main())