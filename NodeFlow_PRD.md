# NodeFlow PRD

## Summary

NodeFlow turns an Android phone into a webcam and microphone for a Windows PC over the local network. The PC runs a PyQt6 desktop app that pairs with the phone through a QR code or manual code entry, receives a TLS encrypted stream of video and audio, and displays it. The phone runs a native Android app (CameraX for capture, a TCP/TLS client for transport), not a browser page.

This document exists as an internal planning reference only. It is not a public facing document and does not reference any earlier attempt at this project by name or version number.

## Goals

1. A phone can pair with the PC reliably over LAN and stream video and audio to the NodeFlow desktop app with acceptable quality and low latency.
2. The Android client is stable through rotation, backgrounding, and reconnects, with no orphaned threads or crashes.
3. Once phase one is solid, the phone's video and audio become usable inside third party apps (Discord, Zoom, OBS, etc) as a selectable camera and microphone source.
4. Development proceeds one feature at a time, each one verified working with real evidence, rather than large batch changes across the whole codebase.

## Non goals (for now)

1. Payment, inventory, or any features outside the core webcam/mic pipeline.
2. A custom, from scratch virtual camera or virtual audio driver. Existing tools are used instead (see Phase 2).
3. Linux support. Planned as Phase 3, not scheduled yet.
4. Any public versioning or branding that references prior attempts at this project.

## Phase 1: Working Pipeline

Target: phone to PC video and audio streaming, viewed inside the NodeFlow app window, fully stable.

Features, tackled and verified individually:

1. Wireless ADB workflow. One time pairing over Wi-Fi debugging, then a single command connects, builds, installs, and launches the app on the phone. No cable needed day to day.
2. Android thread lifecycle cleanup. Move connect, audio capture, and receiver logic off ad hoc `new Thread()` calls into the existing `StreamingViewModel` with proper coroutine scope, so everything cancels cleanly on disconnect or activity destroy.
3. Dead code and duplication removal. Remove the auto firing `TestRawConnect` call, the duplicate `get_lan_ipv4()` implementations, and the `BackendService` wrapper, matching the earlier ponytail audit findings.
4. Video quality and latency verification. Confirm real world frame rate and latency are acceptable, and that the LOW/MED/HIGH quality toggle changes behavior end to end.
5. Audio quality verification. Confirm matching sample rates on both ends (no pitch shifting or "chipmunk" artifacts), and that mic mute toggles live.
6. Reconnect and resilience testing. Kill Wi-Fi mid stream, background the app, rotate the phone. Each case should recover automatically or fail gracefully, never crash.

Definition of done for Phase 1: all six features individually confirmed working, with the app running a 30+ minute session without crash, memory leak, or lost stream.

## Phase 2: Third Party Recognition

Target: NodeFlow's video and audio become available as sources inside other apps.

Approach: use existing, proven tools rather than building custom drivers.

1. Video: use the Windows Frame Server virtual camera platform (available since Windows 10 2004) to register a camera under NodeFlow's own name, so it appears as "NodeFlow Camera" in app source lists. `pyvirtualcam` or equivalent handles feeding decoded frames into it.
2. Audio: route decoded phone audio into VB-Audio Cable's existing virtual input. Full custom branding of the device name is not realistic without a signed driver or a paid rebrand license from VB-Audio, so the workaround is: NodeFlow's own UI calls it "NodeFlow Mic," with a short note directing the user to select "CABLE Input" as their mic in third party apps.
3. Packaging: an installer/setup executable that bundles the required dependencies (OBS's virtual camera driver, VB-Audio Cable) with opt in checkboxes, since NodeFlow will be open source and users should not have to hunt these down manually.

Definition of done for Phase 2: Discord, Zoom, and OBS can each select "NodeFlow Camera" as a video source and "CABLE Input" as an audio source, and both work through a full session without needing to restart NodeFlow.

## Phase 3: Linux Port

Parked until Phase 1 and Phase 2 are complete. Will get its own requirements and workflow documentation when it starts. Not scheduled yet.

## Working Principles

1. Feature by feature, not whole project at once. Each feature is scoped, built, and verified before starting the next.
2. Verification means real runtime evidence (logs, screen recordings, actual test runs), not a report of "done" without proof.
3. No unnecessary abstractions. New code should solve the feature at hand, not add speculative flexibility (see ponytail audit for examples of what to avoid: single use wrapper classes, unused metrics systems, duplicate implementations).
4. Direct commits to main, no feature branches, consistent with current working style.

## Current Known State (for reference)

1. PC side (PyQt6 backend): TLS server, pairing, frame processing, jitter buffer, and metrics code exist but include flagged over-engineering (see ponytail audit) to be trimmed during Phase 1 cleanup.
2. Android side: UI (Material components, CameraX preview, QR scan via ML Kit) already exists. A `StreamingViewModel` exists but is not actually wired into `MainActivity`, which still runs on loose background threads. This is the primary source of instability.
3. No virtual camera or virtual audio code exists yet. `native_bridge.py` is unrelated (a CRC32 helper), not a virtual device implementation.
