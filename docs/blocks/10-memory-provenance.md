# Syndicate Block 10 — Memory with Provenance

## Responsibility

Cross-agent shared memory where every entry carries **provenance** — which agent wrote it, when, under what permission, with what justification. Receiving agents can filter by age / source / permission; auditors can reconstruct who-knew-what-when.

Reference: [`09-memory-files.md`](../../../research/harness-engineering/09-memory-files.md). Motivation from Cognition's "Don't Build Multi-Agents" (shared context matters) and Adaline's product-control-plane observations.

## Why provenance is load-bearing

Shared memory without provenance rots:
- Receiving agents can't tell what's trusted.
- Auditors can't reconstruct decisions.
- Over time, agents contaminate each other's assumptions.

Every entry carries provenance so memory acts like a ledger rather than a blob.

## Entry shape

```python
class MemoryEntry:
    id: UUID
    workflow_id: UUID
    scope: "workflow" | "tenant" | "global"
    kind: "fact" | "decision" | "reference" | "preference"
    content: str                          # terse; not a paragraph
    provenance: Provenance
    created_at: datetime
    expires_at: datetime | None
    supersedes: UUID | None               # newer-than chain

class Provenance:
    actor: AgentRef | "human"
    permission_used: PolicyRef            # what policy allowed this write
    evidence_refs: list[EvidenceRef]      # e.g., Atlas-style citations
    justification: str
    confidence: float                     # 0–1
    signature: Signature
```

## Scopes

- **workflow** — per-workflow memory; dies with the workflow. Good for intra-workflow hand-offs of facts.
- **tenant** — per-tenant persistent memory; lives longer. Typical for accumulated operational knowledge.
- **global** — very rare; tenant-reviewed canonical facts (e.g., "our public holidays").

## Reading with provenance

Receiving agents query with filters:

```python
memory.query(
    kind="fact",
    keywords="order_id for 42",
    min_confidence=0.8,
    max_age_days=30,
    source_in=["verified-data-agent","human"],
)
```

Entries returned include full provenance so the consuming agent can reason:
- "The claim 'account is premium' came from `lookup-agent@1.3` 2 hours ago, confidence 0.95, backed by evidence ID `e47` — I'll trust it."
- Another entry with confidence 0.4 from an experimental agent gets weighted accordingly.

## Writing

Agents can write memory only for operations their policy allows (`memory.write.fact`, `memory.write.preference`). Writes signed; unauthorized writes rejected.

## Supersedence chain

When a fact changes (e.g., "user's address updated"), the new entry's `supersedes` references the old one. Queries by default return the most-recent-non-superseded entry; historical queries can walk the chain.

## TTL & decay

- Facts: TTL per kind (financial balances short; account-level metadata longer).
- Decisions: TTL aligned with workflow lifecycle.
- References: long-lived.
- Preferences: user-controlled lifecycle.

Decay: confidence declines as entries age; agents can set a minimum-confidence threshold in queries.

## Integration with other blocks

- **Permission Plane** reads memory when evaluating conditions.
- **Handoff Protocol** includes `memory_refs` in transferred context rather than inlining facts.
- **Recovery Paths** may query memory for prior similar failures.
- **Visibility Layer** can surface "what memory did the agent use in this step?"

## Cross-tenant isolation

Absolute. No shared reads, no shared writes. Global scope is per-tenant, not across.

## Forgetting & erasure

- User-triggered: "forget fact X" — entry purged; supersedence chain collapses.
- Tenant-compliance: bulk purges as required by data-retention rules.
- Audit: purges are themselves logged (tombstones preserve chain integrity).

## Failure modes

| Mode | Defense |
|---|---|
| Stale memory misinforms agent | Age-decay; confidence thresholds |
| Unauthorized write | Policy gating + signature verification |
| Provenance forgery | Signed provenance; platform validates on read |
| Memory bloat | TTL; scope-bounded |
| Over-reliance on low-confidence facts | Consuming agents set `min_confidence` explicitly |
| Conflicting facts | Supersedence chain; later-in-time wins unless explicitly disputed |

## Metrics

- `memory.entries_by_scope`
- `memory.writes_per_agent`
- `memory.queries_per_workflow`
- `memory.supersedence_events`
- `memory.unauthorized_write_attempts`
- `memory.purge_events`
- `memory.confidence_distribution` per kind
