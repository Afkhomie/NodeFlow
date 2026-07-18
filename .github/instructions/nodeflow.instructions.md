---
description: "Use for NodeFlow v2 project-wide rules covering LAN-only networking, Android/PC requirements, TCP phases, and debugging discipline."
applyTo: "**"
---

# NodeFlow Instructions

## General Rules

- No hardcoded IPs, ports, or device-specific values.
- All network config must come from QR or runtime discovery.
- The system must run on LAN only and must not require the internet.

## PC Requirements

- Use a Python + PyQt6 desktop app.
- Bind the TCP server to the LAN interface at `0.0.0.0`.
- Log all connection events.
- Support multiple failed attempts safely.

## Android Requirements

- Use Java + XML + Gradle.
- Require camera and microphone permissions.
- Parse QR in this format: `nodeflow://connect?host=&port=&code=`.
- Connect via TCP, send a handshake message, and log the connection result.

## Network Rules

- Phase 1 through Phase 3 must use plain TCP only.
- TLS is allowed only in Phase 6.
- Every message must be logged.

## Debugging Rules

- Never assume the connection works.
- Always validate IP correctness, port availability, and server running state.

## Implementation Discipline

- Start from the nearest concrete anchor: a file, failing command, or local behavior.
- Make the smallest root-cause edit that tests one hypothesis.
- Validate immediately after the first substantive change.
- Do not widen scope until the current slice is proven stable.
- Keep UI, controller, transport, and backend responsibilities separated.

## Streaming Rules

- Keep the protocol shape `TYPE|PAYLOAD` unless explicitly asked to change it.
- Preserve handshake compatibility when optimizing media paths.
- Prefer PCM16, small chunks, and low-copy data flow for audio.
- Add buffering only when it reduces jitter without masking transport bugs.

## Response Style

- Be concise.
- Prefer code changes over explanations.
- Avoid restating unchanged context.