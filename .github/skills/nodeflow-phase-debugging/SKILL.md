---
name: nodeflow-phase-debugging
description: 'Use for NodeFlow v2 LAN TCP work, QR bootstrap, handshake, heartbeat, payload transfer, and phased debugging of Android ↔ PC communication.'
argument-hint: 'NodeFlow task, bug, or phase to investigate'
---

# NodeFlow Phase Debugging Skill

## When to Use
- Investigating NodeFlow v2 connection failures
- Implementing or validating Phase 1 to Phase 2 behavior
- Debugging QR bootstrap, TCP handshake, heartbeat, or message logging
- Checking whether a change belongs to the current phase or a later phase

## Scope
- Current focus: LAN TCP server/client, QR connection bootstrap, handshake, heartbeat, and logging
- Planned later: video streaming, audio streaming, recovery, and optimization
- Future only: TLS, multi-device support, multi-stream input, and native performance work

## Workflow
1. Start from a concrete anchor: a failing log, command, file, or test.
2. Identify the controlling layer first: network, protocol, app logic, or platform.
3. Classify the work by phase.
   - If it is outside the current phase, stop and defer it.
   - If the current phase is unstable, do not move forward.
4. Form one local hypothesis about the failure.
5. Choose the cheapest discriminating check that can confirm or reject that hypothesis.
6. Make the smallest root-cause fix only.
7. Validate immediately before expanding scope.
8. If the result is still unstable, return to step 2 instead of broadening the change.

## Completion Checks
- Connection state is clearly logged
- IP, port, and server status are validated
- Handshake outcome is explicit
- Failures are tied to one layer with a clear reason
- No later-phase feature is introduced early

## Decision Rules
- Prefer raw TCP over abstractions early.
- Never assume connection success.
- Do not add architecture changes unless the failure requires them.
- If logs are unclear or missing, fix logging before adding features.
- If connection instability remains, stop at the root cause and do not advance phases.

## Output Format
When used for debugging or implementation, report:
- the phase
- the controlling layer
- the root cause or best current hypothesis
- the smallest change made
- the validation result
- whether the work can safely advance to the next phase
