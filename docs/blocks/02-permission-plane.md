# Syndicate Block 02 — Permission Plane

## Responsibility

Evaluate every proposed agent action against a tenant-specific policy set and return `auto / ask / deny` with rationale. The only gate for every action the platform executes.

Reference: [`41-product-control-plane.md`](../../../research/harness-engineering/41-product-control-plane.md), [`06-permission-modes.md`](../../../research/harness-engineering/06-permission-modes.md).

## Policy language

Semantic policies: operation × target × condition → decision.

```yaml
policies:
  - id: "external-publish-needs-review"
    operation: "publish.external"
    target: "audience=external"
    condition: "quality_score >= 0.9 and claim_coverage >= 0.95"
    decision: "ask"
    approval: { quorum: 1, channel: "slack:#content-review" }

  - id: "research-agent-handoff"
    operation: "agent.handoff"
    target: "to_agent.name in ['research-agent','deep-dive-agent']"
    condition: "from_agent.tenant == to_agent.tenant"
    decision: "auto"

  - id: "hard-deny-crosstenant"
    operation: "*"
    target: "target.tenant != session.tenant"
    decision: "deny"

  - id: "catch-all-ask"
    operation: "*"
    target: "*"
    decision: "ask"
```

## Decision call

```python
def evaluate(action: Action, context: Context) -> PolicyDecision:
    matches = policies.find_matching(action, context)
    most_specific = specificity_order(matches)[0]
    if not most_specific:
        return PolicyDecision(decision="ask", rationale="catch-all")
    ok = all(pred(action, context) for pred in most_specific.conditions)
    return PolicyDecision(
        policy_id=most_specific.id,
        decision=most_specific.decision if ok else "deny",
        rationale=most_specific.explain(action, context),
    )
```

Hard-deny rules always win (short-circuit before specificity).

## Action shape

Policies evaluate against the *structured* action record, never free-form text. An agent's prompt-level description cannot sneak past the policy because only the typed action is evaluated:

```python
Action(
  operation="db.write",
  target={"table": "orders", "scope": "tenant=acme"},
  args={"order_id": "12345", "status": "refunded"},
  agent=AgentRef("refund-agent@1.2"),
  workflow=WorkflowRef("wf-78"),
)
```

## Condition vocabulary

Predicate DSL over stable fields (time, agent metadata, target metadata, memory, prior decisions). No arbitrary code execution.

Supported:
- Time predicates.
- Agent reputation (from eval history).
- Target sensitivity tags.
- Memory lookups (facts with provenance).
- Quality score of draft (integrates with Atlas-Research-like scoring).
- Prior-step outcomes.
- Rate / cooldown (engine-enforced).

## Policy lifecycle

- Stored in a git repo per tenant.
- CI tests policies against scenarios (regression corpus).
- Staged rollout (dev → staging → prod).
- Hot-reload in production.
- Each change linked to an approver + rationale.

## Integration points

- **Orchestrator** calls `evaluate()` before any agent action.
- **Handoff Protocol** uses policy evaluation to decide whether a handoff is permitted.
- **Recovery Paths** may call policies on the fallback action (e.g., escalate-to-human is itself an action).
- **Trace & Eval** records every decision with rationale.

## Adversarial hygiene

- Policies never consume model-generated strings as predicates; they match on structured action fields.
- Conditions cannot invoke arbitrary tools or do network calls (pure DSL).
- Policies cannot be hot-loaded from untrusted sources; git repo + CI is the only path.

## Failure modes

| Mode | Defense |
|---|---|
| Policy silent pass (catch-all too loose) | `catch-all-ask` default; explicit `deny` for unknown |
| Policy evaluation slow | Indexed lookups; per-operation short-circuits |
| Engine unavailable | Fail-closed; workflows pause; alert |
| Policy author mistake | CI test suite with scenario corpus |
| Hot-reload race | Versioned policy snapshots; active workflows pinned to their snapshot |

## Metrics

- `policy.decisions` by kind
- `policy.hard_deny_count`
- `policy.catch_all_ask_count` (drives policy authoring priorities)
- `policy.latency_ms` p95
- `policy.hot_reload_count`
- `policy.ci_failures` (rejects at repo)
- Per-policy hit count + approved/rejected mix
