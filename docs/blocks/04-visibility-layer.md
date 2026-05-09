# Syndicate Block 04 — Visibility Layer

## Responsibility

Show users and operators what every active agent is doing *right now*, with <1s freshness. Publishes an always-available state view of active workflows.

## Why live visibility

Multi-agent systems feel opaque. Users lose trust when five agents are "doing something somewhere" without visibility. A live state surface turns that opacity into observability — and observability is the foundation of user trust.

## State model per workflow

```json
{
  "workflow_id": "...",
  "status": "running|awaiting_approval|paused|escalated|done|failed",
  "started_at": "...",
  "current_step": {
    "step_id": "...",
    "agent": "research-agent@2.1",
    "doing": "Retrieving evidence for claim X",
    "progress": {"sub_steps_done": 3, "sub_steps_total": 7},
    "awaiting": null
  },
  "recent_steps": [
    {"step_id": "...", "agent": "...", "did": "Drafted section 2", "at": "..."}
  ],
  "handoffs_open": [],
  "approvals_pending": [],
  "estimated_completion_at": "..."
}
```

## Delivery

- **Server-Sent Events** (SSE) stream for active workflows.
- **WebSocket** channel for richer interactivity (inspection, intervention).
- **Polling** fallback for simpler integrations.
- **Webhook** push for async notifications (approval requests, escalations).

The state is eventually consistent at sub-second granularity across channels.

## Freshness SLO

- p95 from state change to client visibility: <1s.
- p99: <3s.

Under degradation, the UI indicates stale-state; never silently shows stale info.

## Event sourcing

Visibility reads from the primary trace stream (append-only event log). The layer is a consumer, not a separate source-of-truth:

- Every state change emits an event.
- Visibility layer projects a materialized view per workflow.
- View is durable (restart-safe).

This keeps visibility and audit trace perfectly consistent by construction.

## User-facing UI

A reference UI is shipped (customizable):

- **Workflow list** with status, last-update, agent.
- **Workflow detail** with live current-step, recent steps, pending approvals.
- **Agent view** — drill into a specific agent's current activity.
- **Intervention controls** — pause, approve, reject, interrupt.

Access-controlled; users see only their own workflows; operators see tenant-scoped.

## Operator view

Extra surface for operators:

- All active workflows across the tenant.
- Handoff queue with ages.
- Escalations pending.
- Policy-denial rates.
- Alert stream.

## Privacy

- Cross-tenant: isolation strict; no data leak.
- Within tenant: users see only their own workflows by default; operators see more.
- PII in visibility updates: runs through the redactor before publication — visibility updates are a potential side channel.

## Failure modes

| Mode | Defense |
|---|---|
| Event stream stalls | Heartbeat events every N seconds; UI warns stale |
| State drift (projection out of sync) | Periodic reconcile from primary event log |
| High-cardinality channels | Per-tenant stream fan-out; rate limits on updates |
| Privacy leak via visibility update | Redactor on the publication path |
| Overwhelm on incident bursts | Coalesce rapid updates; sample |

## Metrics

- `visibility.freshness_ms` p95
- `visibility.client_channels_active`
- `visibility.events_published`
- `visibility.stale_warnings` (when freshness SLO missed)
- `visibility.reconcile_count`
- `visibility.redaction_events`
