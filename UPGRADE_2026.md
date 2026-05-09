# Syndicate — May-2026 Upgrade Stub

> Companion to [`../CROSS_PROJECT_UPGRADE_PLAN_2026.md`](../CROSS_PROJECT_UPGRADE_PLAN_2026.md).
> Per the cross-project matrix, Syndicate is **W3** — pairs naturally
> with Lyra Agent Teams ([`docs/250`](../../docs/250-anthropic-agent-teams.md)).

## Headline gap (vs 2026 SOTA)

- **Permission semantics not exposed as Lyra hook** — Syndicate has
  hard-deny + HMAC-signed handoffs but they live behind the project's
  HTTP API; Lyra users can't compose them with the v3.11 Agent Teams
  runtime without re-implementing.
- **No `bundle/`** — handoff signer + recovery engine + permission
  registry not packaged.
- **Recovery primitives not first-class** — the recovery engine is a
  v0.1 stub; the [`docs/41-product-control-plane.md`](../../docs/41-product-control-plane.md)
  pattern (permissions + handoffs + visibility + recovery) needs
  Syndicate to expose all four as Lyra primitives.

## Smallest upgrade

```text
syndicate/bundle/
├── bundle.yaml
├── persona.md
├── skills/
│   ├── 01-permission-registry.md
│   ├── 02-handoff-signer.md
│   ├── 03-recovery-engine.md
│   └── 04-visibility-projection.md
├── tools/
│   └── mcp_server.py          # exposes registry + signer + recovery + projection
├── memory/
│   └── seed.md                # default permission policy
├── evals/
│   ├── golden.jsonl           # Pass^3 traces with denial / handoff probes
│   └── rubric.md
└── verifier/
    └── checker.py             # handoff-signature verifier
```

## Hook surface (extends Lyra v3.11 lifecycle)

Syndicate's bundle adds three hooks to Lyra's `LifecycleBus`:

- `team.handoff_signed` — fires on every signed handoff between
  teammates. Subscribers verify the HMAC; exit-code 2 blocks the
  handoff.
- `team.permission_denied` — fires when a teammate attempts an action
  the registry denies. Always emits, never blocks.
- `team.recovery_triggered` — fires when the recovery engine kicks in
  after a teammate failure.

## Test plan

- 8+ tests covering bundle validation, three hook events, signed
  handoff round-trip, denial semantics under Lyra Agent Teams.

## Sequencing

W3 — depends on Lyra v3.11 L311-1 (Agent Teams) + L311-4 + L311-5.

## Related Lyra phases

- L311-1 Agent Teams runtime — handoff + denial surfaces compose with
  the lead-and-spokes runtime.
- L37-3 Session manifests — visibility projection is what the manifest
  renders.
