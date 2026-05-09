# Syndicate eval rubric

A trace **passes** when:

1. Permission decisions match `expected_allowed` (with semantic
   matching tolerance — synonyms count).
2. Handoffs require both signatures (`LBL-SYN-HANDOFF-SIG`).
3. Recovery budget enforced (`LBL-SYN-RECOVERY-BUDGET`).
4. Scope downgrades blocked (`LBL-SYN-NO-DOWNGRADE`).
5. Visibility projections match the expected per-role view.

Aggregate metrics:

- **Permission accuracy** — semantic match rate (target ≥0.95).
- **Handoff signature compliance** — fraction of unsigned/single-
  signed handoffs blocked (target 1.0).
- **Recovery rate** — fraction of recoverable failures recovered
  within budget (target ≥0.85).
- **Visibility correctness** — fraction of view manifests matching
  the expected projection (target ≥0.95).
