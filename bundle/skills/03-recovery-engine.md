---
name: recovery-engine
description: Automatic rollback on agent failure within iteration budget.
---
# Recovery Engine

When an agent fails mid-handoff:

1. Roll back to the last successfully-signed handoff.
2. Retry the failed handoff with a fresh receiver agent (up to 3
   attempts; `LBL-SYN-RECOVERY-BUDGET`).
3. If all 3 attempts fail, route to human via
   `team.recovery_triggered` on Lyra's `LifecycleBus`.
4. Bright-line violations skip recovery and route to human
   immediately.

Telemetry: `syndicate.recovery.{attempt|exhausted}` per attempt.
