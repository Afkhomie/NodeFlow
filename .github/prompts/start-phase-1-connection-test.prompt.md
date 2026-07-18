---
name: start-phase-1-connection-test
description: "Use for starting NodeFlow Phase 1: establish LAN TCP connection and handshake only."
argument-hint: "Optional setup notes or constraints"
agent: "NodeFlow AI Agent"
---

# Start Phase 1 Connection Test

Goal: establish TCP connection and handshake only.

Task:
- Start the PC TCP server on the LAN IP.
- Connect the Android client using QR data.
- Exchange HELLO <CODE> → OK/REJECT.
- Add full logging on both sides.

Rules:
- No video.
- No audio.
- No TLS.

Output:
- connection result
- handshake result
- minimal fix if the connection fails