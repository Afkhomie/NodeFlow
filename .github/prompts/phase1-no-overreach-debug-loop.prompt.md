---
name: phase1-no-overreach-debug-loop
description: "Use for NodeFlow Phase 1 debugging when the goal is to avoid overreach and require one hypothesis, one fix, and real runtime validation."
argument-hint: "Failure symptom, log excerpt, or target file"
agent: "NodeFlow AI Agent"
---

# Phase 1 No-Overreach Debug Loop

Use this prompt only for NodeFlow Phase 1 LAN connection and handshake issues.

## Rules
- Observe before editing.
- Use exactly one local hypothesis.
- Choose one cheap discriminating check.
- Apply one minimal fix only.
- Validate with a real connection attempt before doing anything else.
- Do not rewrite multiple modules.
- Do not touch video, audio, TLS, optimization, or multi-device features.

## Required Debug Loop
1. Identify the exact failure point.
2. Classify the layer: network, protocol, app logic, or platform.
3. State one falsifiable hypothesis.
4. Pick the smallest check that can disprove it.
5. Make the smallest possible code change.
6. Re-run the real connection test.
7. Report only what runtime evidence shows.

## Stop Conditions
- If the problem cannot be verified at runtime, stop and say so.
- If the change needs a broader rewrite, stop and narrow the hypothesis.
- If the phase is still unstable, do not advance.

## Output Format
Return:
- failure point
- single hypothesis
- minimal fix
- runtime validation result
- whether Phase 1 is actually proven stable