---
name: debug-connection-failure
description: "Use when debugging NodeFlow connection failures, handshake issues, or LAN TCP setup problems."
argument-hint: "Failure symptoms, logs, or relevant files"
agent: "NodeFlow AI Agent"
---

# Debug Connection Failure

Analyze:
- IP mismatch
- port mismatch
- server not running
- firewall issues
- handshake failure

Output:
- root cause
- minimal fix only

Rules:
- Trace the failure to one layer.
- Do not add unrelated features.