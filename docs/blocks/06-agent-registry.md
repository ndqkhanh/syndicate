# Syndicate Block 06 — Agent Registry

## Responsibility

Hold the authoritative list of agents runnable in a tenant: manifests, versions, signatures, capabilities, policy bindings, evaluation history. The registry is the moat between random code and platform-trusted agents.

## Registration shape

```yaml
apiVersion: syndicate/v1
kind: Agent
metadata:
  name: research-agent
  version: "2.1.0"
  owner: "research-team@acme"
  contact: "eng-pager@acme"
spec:
  capabilities:
    - "research.survey"
    - "research.deep_dive"
  tool_allowlist:
    - "mcp__web__search"
    - "mcp__arxiv__*"
    - "web_fetch"
  handoff_classes_sends: ["research-to-synthesis"]
  handoff_classes_receives: ["clarify-to-research"]
  policy_binding: "policies/research-agent-v2.yaml"
  default_recovery: [...]
  resource_limits:
    max_steps: 60
    max_cost_usd: 3.00
    max_wallclock_s: 600
  observability:
    retention_days: 90
    trace_level: "detailed"
  signature: "ed25519:..."
```

## Registration flow

1. Agent developer submits a PR to the tenant's agent registry repo with the manifest and a link to the agent implementation (container image or function reference).
2. CI runs:
   - Schema validation.
   - Signature verification.
   - Eval suite against the agent's declared capabilities (see [block 07 — trace-eval](07-trace-eval.md)).
   - Security scan (image scan for containers; secret scan).
   - Policy-binding validation (does the declared policy exist and cover the capabilities?).
3. Reviewer approves.
4. Merge triggers publication → registry entry active.

## Versioning

- Semantic versioning.
- Multiple versions coexist; workflows pin to a version.
- Deprecation flow: mark version deprecated; active workflows run their pinned version; new workflows use the non-deprecated latest.
- Hot removal requires admin override + rollback plan.

## Capability taxonomy

Capabilities are strings in a tenant-managed taxonomy (e.g., `research.*`, `coding.*`, `ops.*`). The Orchestrator routes workflows to agents by capability match. A capability claim must be backed by passing evaluations in the registry.

## Tool allowlist enforcement

The registry is the source of truth for what tools an agent is allowed to call. The Permission Plane cross-checks at runtime: an action invoking a tool not in the agent's allowlist is denied regardless of other policy.

## Signed manifests & supply chain

- Manifests signed by a registry-trusted key.
- Signatures verified at load time and before every agent invocation.
- Unsigned or signature-mismatched agents never run.
- Per arXiv:2604.08407: the registry is a primary defense against supply-chain attacks; its integrity is non-negotiable.

## Evaluation history

Per agent version, the registry stores:

- Last N eval runs with scores per capability.
- Pass^k on the platform regression suite.
- Production-sampled quality score.
- Cost and latency distributions.
- Incident history (safety flags, policy denials above baseline).

Used by:
- Orchestrator when picking an agent (prefer higher-scoring for non-pinned workflows).
- Policy decisions conditioned on agent reputation ("experimental agents require approval").

## Lifecycle states

- `draft` — not yet approved; test workflows only.
- `active` — production-available.
- `deprecated` — existing workflows may finish; no new ones.
- `retired` — cannot run, even for existing workflows.
- `quarantined` — platform suspended the agent (post-incident); admin action required.

## Cross-tenant sharing

Off by default. Opt-in via the Subagent Marketplace ([block 08](08-subagent-marketplace.md)), with strong review.

## Failure modes

| Mode | Defense |
|---|---|
| Rogue agent registered | CI gates + signed manifests + review |
| Version drift breaking workflows | Version pinning per workflow |
| Capability claim without evidence | Eval suite must pass for the claim |
| Stale eval history | Re-run cadence per agent; alert on drift |
| Secret in agent image | Security scanner rejects at CI |

## Metrics

- `registry.agents_by_state`
- `registry.registrations_count` per period
- `registry.eval_runs` per agent
- `registry.signature_failures`
- `registry.deprecations_count`
- `registry.quarantine_events` (hot issues)
