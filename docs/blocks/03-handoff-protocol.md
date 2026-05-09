# Syndicate Block 03 — Handoff Protocol

## Responsibility

Every transfer of work between agents is a structured, audited handoff with explicit transferred context, authority transition, and integrity signature. Replaces free-form natural-language agent chat.

Reference: [`41-product-control-plane.md`](../../../research/harness-engineering/41-product-control-plane.md) (handoff primitive), [`02-subagent-delegation.md`](../../../research/harness-engineering/02-subagent-delegation.md) (context isolation).

## Why typed handoffs

Cognition's "Don't Build Multi-Agents" argument against multi-agent systems is: agents communicating in natural language lose context, make conflicting implicit decisions, and produce incoherent outputs. Their proposed fix (share all context) is technically correct but scales badly.

Syndicate's answer is a middle path: handoffs are *typed artifacts*. The transferred context is explicit and minimal; the receiving agent knows exactly what it's expected to know, and auditors can later verify what flowed between agents.

## Handoff schema

```python
class Handoff(BaseModel):
    id: UUID
    workflow_id: UUID
    from_agent: AgentRef
    to_agent: AgentRef
    reason: str                          # short why
    transferred_context: dict            # schema-bound by (from, to, kind)
    authority_transition: AuthorityDelta # who has write permission after
    preconditions: list[Predicate]       # must hold at receive time
    expected_outcome_schema: type        # what the receiver must return
    signature: Signature                 # sender signs
    timestamp: datetime
```

`transferred_context` is schema-typed per handoff class:

```yaml
handoff_classes:
  "research-to-synthesis":
    context_schema:
      brief: str
      evidence_ids: list[UUID]
      open_questions: list[str]
      rubric_ref: str
    authority:
      from_loses: ["research.retrieve"]
      to_gains: ["synthesis.draft","synthesis.refine"]
    return_schema: "DraftReport"
```

## Lifecycle

1. **Propose.** Sender agent emits a `Handoff` object via the Orchestrator.
2. **Validate.** Orchestrator checks schema, authority, preconditions.
3. **Policy gate.** Permission Plane evaluates; may block/ask/approve.
4. **Commit.** Sender's authority is reduced; receiver's is elevated. Audit entry written.
5. **Receive.** Receiver agent begins work with the transferred context.
6. **Return.** Receiver's final artifact is matched against `expected_outcome_schema`; if mismatch, handoff fails and recovery fires.

## Authority transitions

Explicit per handoff:

- `from_loses`: what permissions the sender gives up.
- `to_gains`: what permissions the receiver takes on.
- `temporary`: receiver's gains revert after return (default).
- `persistent`: receiver retains post-return (rare; requires elevated policy).

Authority is tracked per workflow, not per agent in the abstract.

## Context minimization

The platform encourages small, targeted transferred context. Conventions:

- Share `evidence_ids` (references), not evidence text — receiver fetches if needed.
- Share `open_questions`, not the full conversation.
- Share decisions made, not the deliberation leading to them.

This preserves Cognition's "share context" discipline where coherence is at stake, without the rot of inlined free text.

## Integrity audit

Every handoff is signed by the sender and verified by the receiver. Tampered handoffs cannot be accepted.

Audit trail per handoff includes:
- `transferred_context_hash`
- `before/after authority snapshots`
- `policy decision`
- `sender/receiver signatures`

## Schema registry

Handoff classes are registered per tenant:

- New handoff classes proposed via PR, CI-tested, reviewed.
- Versioned; existing workflows pin to a version.
- Deprecation flow: old classes supported until active workflows drain.

## Failure modes

| Mode | Defense |
|---|---|
| Context mismatch at receive | Schema validation fails; recovery fires |
| Authority creep | Each handoff explicit; recovery reverts authority on failure |
| Signature mismatch | Reject + audit; potential compromise signal |
| Implicit decisions across agents | Structured classes discourage decision-making inside context |
| Unbounded handoff chains | Orchestrator caps per workflow; nested handoffs audited |

## Metrics

- `handoff.count` by class
- `handoff.success_rate`
- `handoff.schema_mismatch_count`
- `handoff.signature_failures`
- `handoff.authority_creep_alerts` (post-return authority not released)
- `handoff.latency_ms` p95
