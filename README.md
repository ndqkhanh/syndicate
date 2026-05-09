# Syndicate — Multi-Agent Platform (MVP)

Walking-skeleton implementation of the [Syndicate design](architecture.md). Ships the four primitives of the Adaline product control plane — **Permissions**, **Handoffs**, **Visibility**, Recovery (MVP Recovery is implicit: deny/ask-reject halts the workflow) — plus an Agent Registry and orchestrator.

## What works today

- **`AgentRegistry`** — named agents with capabilities + handler callable.
- **`PermissionPlane`** — semantic rules (`operation × target × condition`); hard deny wins; default-ask for unmatched.
- **`HandoffProtocol`** — typed handoff classes with required-key schema validation + HMAC-style signing + tamper detection.
- **`Orchestrator`** — runs a `Workflow` through the plane + registry, emitting `visibility` events per step.
- **`Workflow` / `Step`** — structured workflow data model with status enum (pending/running/allowed/asked/denied/completed/failed).
- **FastAPI surface** — `POST /v1/workflows`, `GET /v1/agents`, `GET /v1/visibility`, `GET /v1/handoffs`, `GET /healthz`.
- **Demo bootstrap** — `research-agent` + `writer-agent` registered out-of-the-box with sensible default rules.

## What is stubbed

- **Recovery paths** are not yet named/configurable — the MVP stops on deny / ask-reject. Design: [block 05](blocks/05-recovery-paths.md).
- **Signed audit log** is not yet wired (handoff signatures exist; workflow-level audit does not).
- **Marketplace** stays local.
- **Async subagents** out of scope for MVP.

## Run locally

From **this project folder**:

```bash
make install    # .venv + harness_core + this project editable
make test       # run tests
make run        # http://localhost:8005/docs
```

Example:

```bash
# List registered agents
curl -s http://localhost:8005/v1/agents | jq

# Run a 2-step workflow
curl -s -X POST http://localhost:8005/v1/workflows \
  -H 'content-type: application/json' \
  -d '{
    "task": "research then draft",
    "steps": [
      {"id":"s1","agent":"research-agent","operation":"research.survey","input":{"topic":"harness engineering"}},
      {"id":"s2","agent":"writer-agent","operation":"writing.draft","input":{"evidence":["e1"]}}
    ]
  }' | jq

# Inspect visibility events
curl -s http://localhost:8005/v1/visibility | jq
```

Expected `/v1/workflows` response:

```json
{
  "workflow_id": "...",
  "completed": true,
  "denied_count": 0,
  "asked_count": 0,
  "summary": "completed=2",
  "steps": [
    {"id":"s1","agent":"research-agent","operation":"research.survey","status":"completed","reason":"","result":{"evidence":["mock evidence 1","mock evidence 2"],"topic":""}},
    {"id":"s2","agent":"writer-agent","operation":"writing.draft","status":"completed","reason":"","result":{"draft":"Draft based on 1 evidence items."}}
  ]
}
```

A `publish.external` step is denied by default — try it to see the deny path.

## Run via Docker

```bash
make docker-up  # postgres sidecar + syndicate on :8005
curl -s http://localhost:8005/healthz
make docker-down
```

## Python API

```python
from syndicate import (
    AgentRecord, AgentRegistry, Decision, HandoffProtocol,
    Orchestrator, PermissionPlane, Rule, Step, Workflow,
)

registry = AgentRegistry()
registry.register(AgentRecord(
    name="hello",
    capabilities=["greet"],
    handler=lambda ctx: {"msg": f"hi {ctx.get('name','stranger')}"},
))

plane = PermissionPlane(rules=[
    Rule(id="allow-all", operation="*", decision=Decision.ALLOW),
])

o = Orchestrator(registry=registry, plane=plane, protocol=HandoffProtocol())

wf = Workflow(task="say hi", steps=[
    Step(id="s1", agent="hello", operation="greet", input={"name": "world"}),
])
result = o.run(wf)
print(result.summary)  # e.g. "completed=1"
```

## Tests

```bash
make test
```

Suite:
- [`tests/test_registry.py`](tests/test_registry.py) — agent registration, duplicates, capability search.
- [`tests/test_permission_plane.py`](tests/test_permission_plane.py) — deny precedence, first-match, conditions, safe-fail on exceptions.
- [`tests/test_handoff.py`](tests/test_handoff.py) — schema validation, signing, tamper detection.
- [`tests/test_orchestrator.py`](tests/test_orchestrator.py) — workflow happy path, deny-stops, ask-rejected-stops, unknown agent, visibility.
- [`tests/test_app.py`](tests/test_app.py) — HTTP endpoints.

## Architecture mapping

| Block | Code |
|---|---|
| [01 Gateway & Router](blocks/01-gateway-router.md) | FastAPI app in `syndicate.app` |
| [02 Permission Plane](blocks/02-permission-plane.md) | `syndicate.permission_plane.PermissionPlane` |
| [03 Handoff Protocol](blocks/03-handoff-protocol.md) | `syndicate.handoff.HandoffProtocol` |
| [04 Visibility Layer](blocks/04-visibility-layer.md) | `Orchestrator.visibility` + `GET /v1/visibility` |
| [05 Recovery Paths](blocks/05-recovery-paths.md) | **stub** — deny/reject halts; full recovery v0.2 |
| [06 Agent Registry](blocks/06-agent-registry.md) | `syndicate.registry.AgentRegistry` |

## Production readiness

- [x] Semantic policy with condition predicates + safe-fail
- [x] Signed + tamper-detectable handoffs
- [x] Visibility event stream
- [x] Deterministic tests with mock agents
- [x] Dockerfile + Postgres sidecar
- [ ] Named recovery paths (v0.2)
- [ ] Persisted workflows (v0.2 Postgres schema)
- [ ] Signed audit log at workflow granularity
- [ ] Async subagents
- [ ] Agent marketplace

## License

MIT

## TUI

A polished terminal interface ships out of the box, powered by the shared
[`harness-tui`](../../packages/harness-tui) package.

```bash
make install     # installs harness-tui editable alongside this project
make tui         # opens the TUI against the running FastAPI backend
make tui-mock    # demo: scripted events, no backend needed
```

Features:

- **Brand theme** with project ASCII logo + spinner pack.
- **Hero sidebar widget**: Handoff inspector with denial reasons.
- 16 built-in slash commands: `/help`, `/plan`, `/why`, `/cost`, `/recipe`,
  `/test`, `/find`, `/voice`, `/theme`, `/resume`, `/clear`, `/auto`,
  `/default`, `/quit`, `/cost tool`, `/cost agent`.
- Differentiators built in:
  - Stacked context-budget bar (system / files / conversation / output).
  - Latency sparkline with TTFT + inter-token measurements.
  - Per-tool / per-subagent token + cost rollup table.
  - Typed `Plan` editor (reorder + edit before execution).
  - Per-hunk diff approval (`y/n/a/d/q`).
  - Permission gates with blast-radius preview (dry-run output).
  - Auto-test / auto-lint loop (`/test on`).
  - Recipes (Goose-style YAML) under `recipes/`.
  - Transcript search (`Ctrl+F`).
  - Dual-cursor composer (input + agent quick-replies).
  - Voice mode (`F9` push-to-talk; `pip install 'harness-tui[voice]'`).
  - Web mode (`--serve` via `textual-serve`).
  - SSH mode (`--ssh` via `asyncssh`).
- **Visual snapshot tests** in CI — every PR diffs the SVG-rendered TUI.

See [`research/tui-state-of-the-art.md`](../../research/tui-state-of-the-art.md)
and [`research/tui-framework-and-rollout.md`](../../research/tui-framework-and-rollout.md)
for the design.
