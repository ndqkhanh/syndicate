# Syndicate Block 09 — Human Escalation

## Responsibility

First-class pause/resume semantics for human-in-the-loop. Handle approvals, rejections, interventions, and takeovers without losing workflow state.

Reference: [`23-human-in-the-loop.md`](../../../research/harness-engineering/23-human-in-the-loop.md).

## Escalation triggers

- Permission Plane decision = `ask`.
- Recovery path reaches `escalate_human`.
- Safety monitor flag of level ≥ 2.
- Explicit agent request ("I need guidance on X").
- Cross-channel evidence mismatch in trace.

## Escalation message shape

```json
{
  "workflow_id": "...",
  "step_id": "...",
  "reason": "action.destructive: db.schema.migrate with no rollback",
  "context_summary": "Research agent proposed applying migration 042 to prod.",
  "expected_effect": "Adds `user_pref` column, backfills nulls.",
  "blast_radius": "service",
  "reversibility": "non-reversible",
  "alternatives_considered": [...],
  "urgency": "sev3",
  "trace_url": "...",
  "quorum": 1,
  "timeout_s": 1800,
  "channels": ["slack:#db-oncall", "pagerduty:db-oncall"]
}
```

Rendered as an interactive card on each channel (Slack/Teams/Discord) with Approve / Reject / Request-More-Info / Take-Over.

## Actions on escalation

- **Approve:** workflow resumes; action proceeds; approval logged.
- **Reject (with reason):** workflow retries via next recovery path, or aborts if none remain.
- **Request more info:** workflow stays paused; agent provides additional context in response; re-notify approvers.
- **Take-over:** human takes control of the workflow (manual steps executed on behalf of the agent, audited).

## Take-over mode

Sometimes the human decides the agent's approach is wrong entirely. Take-over mode:

- Pauses automated execution.
- Human uses the platform's operator console to perform steps manually.
- Each human action is logged in the same trace with `actor=human@...`.
- Workflow can resume automated mode after manual resolution.

Take-over is auditable; rollback paths remain available.

## Quorum

- Default: 1.
- Schema changes, destructive ops, cross-tenant: 2.
- Policy-driven per operation class.

## Channel fallback

Primary channel first; if unacked within percentage-of-timeout, cascade to secondary. Pager only for sev1/sev2.

## Pause / resume semantics

- Workflow state is durable at any point.
- Pauses can last minutes (typical) or days (research workflows awaiting stakeholder input).
- On resume: workflow picks up from the paused step with the human's decision as input.
- Safety re-check on resume: did conditions change while paused? If yes, re-evaluate policies.

## Adversarial hygiene

- Escalation cards are rendered by the platform from structured data, never raw agent output (which could carry injection).
- Cryptographic receipt on each message → approver dashboard verifies authenticity.
- Approvers cannot be spoofed: authz flows through the platform's identity provider.

## Proposal quality

The escalation card is generated from structured data, with the agent's summary text wrapped and labeled. Approvers see:

- What Aegis intends (action, target, args summary).
- Why (trace hop, prior decisions).
- Effect + reversibility.
- Alternatives.
- Pre-emptive "no undo" warnings on non-reversible operations.

Cards missing any of the above fail validation and are regenerated before send.

## Failure modes

| Mode | Defense |
|---|---|
| Approver channel down | Channel cascade; pager fallback |
| Rubber-stamp approval | Approver analytics; fast-approval pattern detection |
| Decision timeout on critical incident | Paged escalation; never auto-approve on timeout |
| Take-over confusion | Clear UI mode indicator; audit distinguishes human vs agent steps |
| Escalation flood | Per-channel rate limit with deduplication on similar messages |

## Metrics

- `escalation.count` by reason
- `escalation.approval_latency_ms` p50/p95
- `escalation.channel_cascade_count`
- `escalation.take_over_count`
- `escalation.timeout_count`
- `escalation.reject_rate` per operation class
- `approver.rubber_stamp_indicator`
