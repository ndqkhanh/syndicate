---
name: visibility-projection
description: Projected view manifests per role.
---
# Visibility Projection

The same underlying state, projected per viewer role:

| Role | Sees |
|---|---|
| `operator` | full state, all handoffs, all recoveries |
| `end-user` | task progress, current step, ETA |
| `auditor` | every signed handoff, every recovery, every deny |
| `external` | only the agreed-on contract surface |

Projections are **typed** — view manifests in
`lyra_core.sessions.manifest` (v3.7 L37-3) carry the `ViewKind`
that drives this rendering.
