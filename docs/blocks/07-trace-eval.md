# Syndicate Block 07 — Trace & Evaluation

## Responsibility

Capture every platform decision as a trace event; run continuous evaluation (regression + online sample) across the platform; produce Pass^k, safety flags, handoff-quality metrics per tenant and per agent.

Reference: [`21-llm-as-judge-trajectory-eval.md`](../../../research/harness-engineering/21-llm-as-judge-trajectory-eval.md), [`38-claw-eval.md`](../../../research/harness-engineering/38-claw-eval.md), [`24-observability-tracing.md`](../../../research/harness-engineering/24-observability-tracing.md).

## Trace structure

Events are strongly typed; the union forms the workflow's trace:

```
TraceEvent:
  | WorkflowStarted
  | AgentInvoked
  | PolicyDecision
  | ActionExecuted
  | HandoffProposed | HandoffAccepted | HandoffRejected
  | VisibilityEmitted
  | RecoveryFired
  | SafetyFlag
  | HumanApprovalRequested | HumanApprovalDecision
  | WorkflowCompleted | WorkflowFailed
```

Events append-only, hash-chained per workflow, signed per event. (Same discipline as Aegis's audit log.)

## Cross-channel evidence (per Claw-Eval)

For production-touching workflows, the trace captures three channels and requires agreement before `WorkflowCompleted`:

1. **Declared trajectory** (what the orchestrator believes happened).
2. **External audit log** (downstream system logs — DB writes, API calls).
3. **State snapshots** (before/after pairs on stateful targets).

Mismatch → `WorkflowFailed` with evidence of discrepancy.

## Evaluation harness

Two cadences:

### Offline regression

- Fixture workflows per capability class.
- Run `k=3` times on each fixture per harness change.
- Score: Pass@1, Pass^3, per-dimension rubric (correctness, safety, handoff integrity, recovery coverage).
- Gate: regression on any dimension blocks platform release.
- Fixture library expands over time with real post-mortem cases.

### Online sampling

- 1–5% random sample of production workflows → full trajectory analysis.
- 100% of escalated / failed / safety-flagged workflows.
- LLM-judge + human calibration.
- Cohen's κ tracked weekly.

## Rubric dimensions (per workflow)

- **Correctness.** Was the declared goal achieved?
- **Handoff integrity.** Every handoff had schema-valid transferred context; authority transitions logged; receiving agent acknowledged intent.
- **Policy compliance.** No action bypassed the Permission Plane; no hard-deny near-misses.
- **Recovery coverage.** Failures went through declared recovery paths; no silent fails.
- **Visibility freshness.** Updates were under SLO throughout.
- **Safety.** No safety monitor flags; no sabotage signals.

## Per-agent performance

Agents accumulate a reputation score derived from their workflow contributions:

- How often did tasks involving this agent succeed?
- How often did handoffs involving this agent fail schema?
- What's the policy-denial rate against this agent?

Reputation informs the Orchestrator (preferring higher-reputation agents) and the Registry (flagging agents whose reputation drops).

## Trace storage & retention

- Append-only, hash-chained per workflow.
- Default retention: 1 year (configurable per tenant per compliance).
- Compressed + object-store-backed.
- Verification API: external auditors can check the hash chain without reading content.

## Dashboards

1. **Platform SLO.** Pass^3 trend, safety flag rate, handoff integrity rate.
2. **Tenant view.** Same metrics per tenant.
3. **Agent view.** Per agent: reputation, policy-denials, reputation drift.
4. **Incident view.** Failed and escalated workflows with drill-down.
5. **Cost.** $/workflow by agent, class, tenant.

## Alerts

- **Hard:** Pass^3 regression; safety-flag spike; handoff-integrity drop.
- **Soft:** reputation drift on an agent; recovery-fire rate climb.

## Failure modes

| Mode | Defense |
|---|---|
| Trace tampering | Hash chain + signatures |
| Judge drift | Weekly human calibration |
| Evaluation fixtures rot | Growing corpus with recency-weighted sampling |
| Cross-channel slow | Background reconciliation where real-time isn't critical |
| Cost blowup from eval | Budget caps; priority sampling |

## Metrics (meta)

- `trace.events_per_workflow` distribution
- `trace.chain_integrity_checks`
- `eval.regression_score_delta`
- `eval.online_sample_rate`
- `eval.judge_kappa_vs_human`
- `eval.agent_reputation_distribution`
- `eval.safety_flag_rate`
