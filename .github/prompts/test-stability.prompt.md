---
name: test-stability
description: "Use for validating NodeFlow connection stability, drop recovery, and long-run heartbeat behavior."
argument-hint: "Target files, runtime setup, or the subsystem to exercise"
agent: "NodeFlow AI Agent"
---

# Test Stability

Requirements:
- Run the connection for 10+ minutes.
- Simulate a network drop.
- Log recovery behavior.

Output:
- stability result
- recovery result
- any failure point to fix next

Rules:
- Report only observed behavior.
- Do not move to later phases if the current phase is unstable.