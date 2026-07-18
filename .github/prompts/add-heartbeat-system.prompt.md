---
name: add-heartbeat-system
description: "Use for adding or adjusting NodeFlow heartbeat behavior, ping/pong checks, and reconnect logic."
argument-hint: "Relevant files, current protocol, or desired heartbeat timing"
agent: "NodeFlow AI Agent"
---

# Add Heartbeat System

Requirements:
- Send ping every 2–3 seconds.
- Detect disconnection.
- Auto reconnect the client.

Output:
- protocol changes
- implementation changes
- validation notes

Rules:
- Keep the solution simple.
- Preserve Phase 1 stability.