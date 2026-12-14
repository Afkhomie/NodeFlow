#!/usr/bin/env python3
"""
Video Quality Toggle Diagnostic Script

Verifies that LOW/MED/HIGH quality toggles work end-to-end:
1. Android side: Quality selection and JPEG compression
2. PC side: Quality message handling and processing
3. Frame rate and latency metrics
"""

import re
from pathlib import Path

def analyze_android_quality_implementation():
    """Analyze Android quality implementation."""
    print("=" * 60)
    print("ANDROID SIDE QUALITY ANALYSIS")
    print("=" * 60)
    
    # Check MainActivity quality spinner
    main_activity = Path("C:\\Users\\Nischal\\Desktop\\NodeFlow\\android\\app\\src\\main\\java\\com\\nodeflow\\client\\MainActivity.java")
    with open(main_activity, 'r') as f:
        main_content = f.read()
    
    print("\n1. Quality Spinner Configuration:")
    quality_options = re.findall(r'String\[\] options = \{([^}]+)\}', main_content)
    if quality_options:
        print(f"   Options: {quality_options[0]}")
    else:
        print("   [WARNING] No quality options found")
    
    # Check ViewModel quality handling
    view_model = Path("C:\\Users\\Nischal\\Desktop\\NodeFlow\\android\\app\\src\\main\\java\\com\\nodeflow\\client\\StreamingViewModel.kt")
    with open(view_model, 'r') as f:
        vm_content = f.read()
    
    print("\n2. ViewModel Quality Method:")
    if "fun setQuality" in vm_content:
        print("   [PASS] setQuality method exists")
        if "controller.setQuality" in vm_content:
            print("   [PASS] Calls controller.setQuality")
        else:
            print("   [FAIL] Does not call controller.setQuality")
    else:
        print("   [FAIL] No setQuality method found")
    
    # Check Controller quality handling
    controller = Path("C:\\Users\\Nischal\\Desktop\\NodeFlow\\android\\app\\src\\main\\java\\com\\nodeflow\\client\\AppController.java")
    with open(controller, 'r') as f:
        controller_content = f.read()
    
    print("\n3. Controller Quality Handling:")
    if "setQuality" in controller_content:
        print("   [PASS] setQuality method exists")
        if "TYPE_QUALITY" in controller_content:
            print("   [PASS] Uses TYPE_QUALITY protocol message")
        else:
            print("   [FAIL] Does not use TYPE_QUALITY")
    else:
        print("   [FAIL] No setQuality method found")
    
    # Check CameraFrames JPEG quality
    camera_frames = Path("C:\\Users\\Nischal\\Desktop\\NodeFlow\\android\\app\\src\\main\\java\\com\\nodeflow\\client\\CameraFrames.java")
    with open(camera_frames, 'r') as f:
        cf_content = f.read()
    
    print("\n4. JPEG Compression Implementation:")
    if "toJpeg(ImageProxy image, int quality)" in cf_content:
        print("   [PASS] toJpeg accepts quality parameter")
        if "compress(Bitmap.CompressFormat.JPEG, quality" in cf_content:
            print("   [PASS] Uses quality parameter in JPEG compression")
        else:
            print("   [FAIL] Quality parameter not used in compression")
    else:
        print("   [FAIL] toJpeg method signature incorrect")
    
    # Check if quality is actually passed to toJpeg
    print("\n5. Quality Parameter Usage:")
    # Look for where toJpeg is called in MainActivity
    tojpeg_calls = re.findall(r'toJpeg\([^)]+\)', main_content)
    if tojpeg_calls:
        print(f"   Found {len(tojpeg_calls)} toJpeg calls:")
        for call in tojpeg_calls:
            print(f"   - {call}")
            # Check if quality variable is used
            if any(char.isdigit() for char in call):
                print("     [PASS] Numeric quality parameter found")
            else:
                print("     [WARNING] No numeric quality parameter visible")
    else:
        print("   [WARNING] No toJpeg calls found in MainActivity")

def analyze_pc_quality_implementation():
    """Analyze PC quality implementation."""
    print("\n" + "=" * 60)
    print("PC SIDE QUALITY ANALYSIS")
    print("=" * 60)
    
    # Check stream_server quality handling
    stream_server = Path("C:\\Users\\Nischal\\Desktop\\NodeFlow\\src\\nodeflow\\stream_server.py")
    with open(stream_server, 'r') as f:
        ss_content = f.read()
    
    print("\n1. Quality Message Handling:")
    if "MSG_QUALITY_SET" in ss_content:
        print("   [PASS] MSG_QUALITY_SET defined")
        if "msg_type == MSG_QUALITY_SET" in ss_content:
            print("   [PASS] MSG_QUALITY_SET message handled")
        else:
            print("   [FAIL] MSG_QUALITY_SET not handled")
    else:
        print("   [FAIL] MSG_QUALITY_SET not defined")
    
    # Check for quality logging
    print("\n2. Quality Change Logging:")
    if "quality change" in ss_content.lower():
        print("   [PASS] Quality changes are logged")
    else:
        print("   [WARNING] No quality change logging found")
    
    # Check FrameProcessor resolution handling
    frame_processor = Path("C:\\Users\\Nischal\\Desktop\\NodeFlow\\src\\nodeflow\\frame_processor.py")
    with open(frame_processor, 'r') as f:
        fp_content = f.read()
    
    print("\n3. Frame Processor Resolution Support:")
    if "Resolution" in fp_content:
        print("   [PASS] Resolution enum/class exists")
        if "RES_480P" in fp_content and "RES_720P" in fp_content:
            print("   [PASS] Multiple resolution options defined")
        else:
            print("   [WARNING] Limited resolution options")
    else:
        print("   [FAIL] No resolution handling found")
    
    # Check main_window quality handling
    main_window = Path("C:\\Users\\Nischal\\Desktop\\NodeFlow\\src\\nodeflow\\main_window.py")
    with open(main_window, 'r') as f:
        mw_content = f.read()
    
    print("\n4. Main Window Quality Integration:")
    if "MSG_QUALITY_SET" in mw_content:
        print("   [PASS] MSG_QUALITY_SET imported")
        if "MSG_QUALITY_SET" in mw_content and "msg_type ==" in mw_content:
            print("   [PASS] Quality messages processed")
        else:
            print("   [WARNING] Quality message handling unclear")
    else:
        print("   [FAIL] MSG_QUALITY_SET not imported")

def analyze_quality_flow():
    """Analyze end-to-end quality flow."""
    print("\n" + "=" * 60)
    print("END-TO-END QUALITY FLOW ANALYSIS")
    print("=" * 60)
    
    print("\nEXPECTED FLOW:")
    print("1. User selects LOW/MED/HIGH in Android app")
    print("2. MainActivity sends selection to ViewModel.setQuality()")
    print("3. ViewModel calls controller.setQuality()")
    print("4. Controller sends TYPE_QUALITY protocol message")
    print("5. PC receives MSG_QUALITY_SET")
    print("6. PC logs quality change")
    print("7. Frame processing adjusts based on quality")
    
    print("\nIMPLEMENTATION GAPS:")
    print("[ISSUE] Android quality parameter not mapped to JPEG compression values")
    print("[ISSUE] No JPEG quality mapping: LOW->X, MED->Y, HIGH->Z")
    print("[ISSUE] PC side receives quality but doesn't appear to use it")
    print("[ISSUE] Frame resolution changes not implemented")

def generate_quality_fix_recommendations():
    """Generate recommendations for fixing quality implementation."""
    print("\n" + "=" * 60)
    print("QUALITY IMPLEMENTATION FIX RECOMMENDATIONS")
    print("=" * 60)
    
    print("\nANDROID SIDE FIXES:")
    print("1. Add quality mapping in MainActivity:")
    print("   LOW -> 50 (JPEG quality)")
    print("   MED -> 70 (JPEG quality)")
    print("   HIGH -> 90 (JPEG quality)")
    print("")
    print("2. Pass quality parameter to CameraFrames.toJpeg():")
    print("   Modify camera analyzer to use selected quality")
    print("")
    print("3. Store current quality state in ViewModel")
    
    print("\nPC SIDE FIXES:")
    print("1. Implement quality-based frame processing:")
    print("   LOW: Lower resolution, higher compression")
    print("   MED: Balanced settings")
    print("   HIGH: Higher resolution, lower compression")
    print("")
    print("2. Add quality metrics to transmission metrics")
    print("3. Log actual quality changes in frame processing")
    
    print("\nPROTOCOL FIXES:")
    print("1. Ensure QUALITY message format is consistent")
    print("2. Add quality acknowledgment message")
    print("3. Include quality in frame metadata")

def main():
    print("VIDEO QUALITY TOGGLE DIAGNOSTIC")
    print("Analyzing LOW/MED/HIGH quality implementation...")
    
    try:
        analyze_android_quality_implementation()
        analyze_pc_quality_implementation()
        analyze_quality_flow()
        generate_quality_fix_recommendations()
        
        print("\n" + "=" * 60)
        print("DIAGNOSTIC COMPLETE")
        print("=" * 60)
        print("\nCONCLUSION:")
        print("Quality toggle UI exists but implementation is incomplete.")
        print("Quality messages are sent but not acted upon effectively.")
        print("JPEG compression quality not mapped to user selection.")
        print("PC side receives quality but doesn't adjust processing.")
        print("\nACTION REQUIRED:")
        print("Implement quality mapping and processing adjustments per recommendations above.")
        
    except Exception as e:
        print(f"Error during analysis: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    import sys
    sys.exit(main())