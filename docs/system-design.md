# Syndicate — System Design

## Topology

Syndicate is a multi-tenant platform. Each tenant has an isolated deployment of the control plane; agents are sandboxed per tenant; no cross-tenant data flow by default.

```
                User / API
                    │
                    ▼
             ┌─────────────┐
             │   Gateway   │ ← authn, authz, session scoping, rate
             └──────┬──────┘
                    │
                    ▼
             ┌──────────────┐
             │ Orchestrator │  ← central control loop
             └──────┬───────┘
         ┌──────────┼───────────┬──────────────┐
         ▼          ▼           ▼              ▼
  Permission   Handoff    Visibility     Recovery
    Plane     Protocol      Layer         Paths
         │          │           │              │
         └──────────┴─────┬─────┴──────────────┘
                          ▼
                   Agent Runtime Pool
              ┌─────────┬─────────┬─────────┐
              │ Agent A │ Agent B │ Agent C │  (subprocesses / containers)
              └─────────┴─────────┴─────────┘
                          │
                          ▼
                  MCP tool plane

  ↕ Agent Registry
  ↕ Trace + Eval + Audit
  ↕ Memory (provenance-tagged)
  ↕ Human Escalation channels
```

## Data model

```python
class Tenant:
    id: UUID
    policies_uri, registry_uri, memory_scope

class AgentRecord:          # registered in Registry
    id: UUID
    name: str
    version: str             # semver
    capabilities: list[Capability]
    tool_allowlist: list[str]
    policy_binding: PolicyRef
    signed_manifest: Signature
    deprecated: bool

class Workflow:
    id: UUID
    tenant: UUID
    initial_agent: AgentRef
    current_step_ref: StepRef

class Step:
    id: UUID
    workflow: UUID
    agent: AgentRef
    action: Action
    permission_decision: PolicyDecision
    handoff_out: Handoff | None
    recovery_paths: list[RecoveryRef]
    visibility_state: str

class Handoff:
    id: UUID
    from_agent: AgentRef
    to_agent: AgentRef
    transferred_context: dict    # schema-bound
    authority_transition: AuthorityDelta
    reason: str
    signature: str

class PermissionDecision:
    policy_id: str
    decision: "auto"|"ask"|"deny"
    rationale: str

class RecoveryPath:
    id: str
    kind: "retry"|"alternate_agent"|"simpler_workflow"|"escalate_human"
    config: dict
```

## Public API

```
POST /v1/workflows                  # start
GET  /v1/workflows/{id}             # state
GET  /v1/workflows/{id}/visibility  # live-state snapshot
POST /v1/workflows/{id}/approve/{step_id}
POST /v1/workflows/{id}/interrupt
GET  /v1/workflows/{id}/trace       # full trace (consented)

POST /v1/agents                     # register (signed manifest)
GET  /v1/agents
GET  /v1/agents/{id}/evaluations

POST /v1/policies/evaluate          # dry-run a policy against a scenario
POST /v1/policies/test              # run test suite on policy repo
```

## Agent manifest

```yaml
apiVersion: syndicate/v1
kind: Agent
metadata:
  name: research-agent
  version: "2.1.0"
  owner: "research-team@acme"
spec:
  capabilities:
    - "research.survey"
    - "research.deep_dive"
  tool_allowlist:
    - "mcp__web__search"
    - "mcp__arxiv__*"
    - "web_fetch"
  policy_binding: "policies/research-agent-v2.yaml"
  default_recovery:
    - kind: retry
      max_attempts: 2
    - kind: alternate_agent
      agent: "research-agent-lite"
    - kind: escalate_human
      channel: "slack:#research-ops"
  signature: "ed25519:..."
```

Registration requires a valid signature from a registry-trusted signer.

## Policy engine

Same semantic-policy language style as Aegis-Ops, adapted for multi-agent:

```yaml
policies:
  - operation: "research.publish_report"
    target: "audience=external"
    condition: "quality_score >= 0.9 and contains_citations"
    decision: "ask"
    approval: { quorum: 1, channel: "slack:#review" }

  - operation: "agent.handoff"
    condition: "from_agent.version == to_agent.expected_caller_version"
    decision: "auto"

  - operation: "agent.handoff"
    condition: "always"
    decision: "deny"        # default-deny on handoff version mismatch
```

## Deployment

- Per-tenant control plane (containerized, k8s preferred).
- Agent runtime pool: each registered agent runs in its own sandbox (container / serverless function).
- MCP tool plane: per-tenant, pinned versions.
- State: Postgres for metadata; object store for artifacts; Redis for active workflow state.
- Trace: append-only object store with hash chain.

## SLOs

| Metric | Target |
|---|---|
| Gateway authn + route | p95 < 40ms |
| Permission decision | p95 < 50ms |
| Handoff commit | p95 < 100ms (includes audit write) |
| Visibility freshness | p95 < 1s |
| Orchestrator critical-path overhead | < 200ms added to agent work |
| Trace durability | 100% (write-ahead) |
| Pass^3 on platform regression suite | ≥ 0.85 |

## Failure handling

| Failure | Response |
|---|---|
| Agent crashes | Recovery path fires; step marked failed; audit entry |
| Handoff schema mismatch | Receiver refuses; handoff logged; recovery |
| Policy engine unavailable | Fail-closed; workflow paused; alert |
| Marketplace agent pull fails | Registered fallback version used if available |
| Memory write conflict | Serialized writes with provenance; retry once |
| Visibility broadcast lag | Degrade to poll-mode; alert |

## Security

- **Per-tenant isolation.** Data, agents, policies, memory, traces.
- **Signed manifests.** Agents cannot run without a valid manifest signature.
- **Supply chain.** Per arXiv:2604.08407: direct vendor endpoints for LLMs; transparency logs on any router; response anomaly screening.
- **Prompt-injection defense.** Tool outputs wrapped UNTRUSTED; agent prompts forbid taking instruction from tool output or handoff context (handoff context is authority-scoped, not command-issuing).
- **Handoff provenance.** Every handoff signed; receiver verifies before trusting.
- **Audit log.** Append-only, hash-chained, signed (same discipline as [Aegis-Ops block 07](../aegis-ops/blocks/07-audit-observability.md)).

## Scaling

- Orchestrator is the hot path; horizontally scalable.
- Agent runtimes scale independently per agent.
- Hundreds of concurrent workflows per tenant supported; thousands with horizontal scaling.
- MCP tool plane is a shared hot spot; caching + rate limiting are load-bearing.

## Cost model

Per-workflow ballpark (enterprise knowledge-work scenarios):

- 5–15 LLM calls across agents, $0.10–$2.00 depending on models.
- Tool calls: free for in-tenant MCP; variable for vendor MCP.
- Orchestration overhead: <5% of LLM spend.

Cost attribution per tenant × workflow × agent × step.

## Roadmap (post-v1)

- **Federated marketplace** with trusted publishers.
- **Learned policy assistance** — suggest policy patches from prior denials.
- **Time-travel debug** — replay a workflow from any step with substituted decisions.
- **Multi-tenant policy templates** — share best-practice policies across tenants (opt-in).
- **Cross-tenant analytics** (anonymized) for platform tuning.

## Anti-scope

- No coding product → Orion-Code.
- No deep-research product → Atlas-Research.
- No prod ops product → Aegis-Ops.
- No voice product → Harmony-Voice.
- Syndicate is the platform that can *host* domain-specific agents built on the other four systems.
