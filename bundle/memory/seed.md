# Syndicate seed memory

## Default permission registry

| Permission | Intent | Roles |
|---|---|---|
| `read-public` | inspect public state | analyst, support, end-user |
| `read-private` | inspect customer-scoped data | support, analyst+approval |
| `propose-mutation` | propose change without applying | engineer |
| `apply-mutation` | apply approved mutation | engineer+approval |
| `destructive` | delete / drop / truncate | requires HITL + approval |

## Default recovery budget

- 3 attempts per handoff.
- 60-second timeout per attempt.
- Bright-line violations skip recovery.

## Default visibility roles

- `operator` — full read/write.
- `end-user` — task progress only.
- `auditor` — full audit log read-only.
- `external` — agreed-contract surface only.
