# Syndicate Block 05 — Recovery Paths

## Responsibility

Every action must declare, up-front, at least one named recovery path. On failure, the recovery cascade runs in declared order; silent failure is forbidden.

## Why pre-declared

Silent failures are the second-most-common way multi-agent systems disappoint users (first: bad handoffs). Error handling that's "figured out at the point of failure" tends to be missing, inconsistent, or hostile (throw exception → opaque stack trace to user).

Forcing designers to *name* recovery paths at design time raises the floor. The library of standard paths is small, so declaration is cheap.

## Standard recovery path library

- **`retry`** — run again with backoff; optionally with a refined prompt or hint.
- **`alternate_agent`** — route the same work to a different registered agent (from the registry).
- **`simpler_workflow`** — fall back to a less ambitious version of the work (e.g., drop the optional subagent; skip the subjective verifier).
- **`escalate_human`** — pause and route to the human escalation block.
- **`graceful_abort`** — finalize the workflow as "partial success"; return whatever was produced with an explicit completeness note.
- **`rollback`** — undo prior successful steps to a checkpoint.

Custom paths require platform-level registration + review.

## Declaration on every action

Each action's recovery chain is typed:

```yaml
action:
  operation: research.retrieve
  target: ...
  args: ...
recovery:
  - { kind: retry, max_attempts: 2, backoff_s: 1 }
  - { kind: alternate_agent, agent: "research-agent-lite" }
  - { kind: simpler_workflow, fallback_config: {...} }
  - { kind: escalate_human, channel: "slack:#research-ops" }
```

Default recovery is defined per agent in its manifest; individual actions can override.

## Cascade semantics

On action failure:

1. Try recovery path 1.
2. If it fails or its predicate rejects, try path 2.
3. Continue until success or all paths exhausted.
4. If all exhausted → `graceful_abort` with full trace + reason.

Each recovery attempt is itself an action subject to the Permission Plane (so, e.g., escalating to a human can be policy-gated).

## Rollback

For workflows with committed external side effects (DB writes, external API calls), `rollback` requires explicit rollback actions per operation. Not all operations are rollback-able; those must say so in the manifest, which increases the approval bar up-front.

## Escalate-human interface

Handoff target: Human Escalation block ([09-human-escalation.md](09-human-escalation.md)). The escalation carries:
- Workflow context (brief, state, trace pointer).
- The failing action + attempted recoveries.
- What the human is being asked to do.
- Urgency level.

## Retry intelligence

`retry` is not just "run it again." Refinement hints:

- On policy denial: refine the action's scope.
- On tool error: sanitize args.
- On timeout: reduce scope (smaller search, fewer items).

Retry uses the same model but with the failure context in the prompt; if the agent repeatedly fails, recovery advances to the next path.

## Visibility integration

Recovery actions appear in the Visibility Layer: the user sees "retrying (1/2)" and then "trying alternate agent". Transparency keeps trust intact during failures.

## Anti-patterns this block blocks

- **Hidden retries.** All retries are visible.
- **Silent abort.** Every abort emits a `graceful_abort` event with reason.
- **Infinite recovery.** Each path has a max-attempt cap.
- **Recovery that mutates state unexpectedly.** Recovery actions pass through the Permission Plane.

## Failure modes

| Mode | Defense |
|---|---|
| Recovery itself fails | Fall-through to next path; hard graceful_abort at end |
| Recovery loops | Attempt caps; structurally required |
| Recovery mutates in ways the user didn't expect | Permission Plane evaluates recovery too |
| Undeclared recovery | Orchestrator refuses to execute actions without a recovery chain |

## Metrics

- `recovery.invocations` by path kind
- `recovery.success_rate` per path
- `recovery.cascade_depth` histogram
- `graceful_abort_count`
- `recovery.latency_ms` p95
- Percentage of actions that never needed recovery (should be ≥ 90% in mature deployments)
