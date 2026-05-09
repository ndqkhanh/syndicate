# Syndicate — Architecture

## What Syndicate is

Syndicate is a **multi-agent product platform**: the control-plane-first framework for building products where multiple specialized agents collaborate under explicit governance. Where LangChain Deep Agents is a runtime for a single deep agent, Syndicate is the product scaffolding for an organization running many agents together — with semantic permissions, structured handoffs, user-visible state, and named recovery paths.

Design bet: Adaline Labs' 1-in-10-ships observation — most multi-agent systems die in production because the *product control plane* is missing, not because the agents are weak. Syndicate is that plane, productized.

## Honest baselines

| Baseline | Shape |
|---|---|
| AutoGen (Microsoft) | Agent + group-chat framework; flexible; minimal product-layer primitives |
| CrewAI | Role-based agent teams; growing ecosystem; light governance |
| LangChain Deep Agents | Single-deep-agent harness with subagents and filesystem; not a multi-agent platform |
| MetaGPT | SDLC-structured multi-agent for software; opinionated |
| Claude Agent SDK | Single-harness framework; subagents but not multi-tenant platform |

None of the above ship the Adaline four-primitive control plane (Permissions × Handoffs × Visibility × Recovery) as first-class. Syndicate does.

## Design targets (hypotheses)

- **Handoff loss rate:** ≥ 50% reduction vs free-form multi-agent chat baselines on internal regression suite. **Assumption:** structured handoff schemas + explicit authority transitions + handoff-integrity audit.
- **Permission compliance:** 100% of agent actions pass through semantic policy evaluation before execution; zero "accidental authority" incidents. **Assumption:** policy engine is the single gate.
- **Visibility coverage:** every active agent's current step is user-visible within 1 second at p95.
- **Recovery discoverability:** every agent action maps to at least one named recovery path before it is permitted to run.

Targets are hypotheses; realizing them requires building and evaluating. Syndicate's value case is: without these primitives, multi-agent systems fail in predictable, avoidable ways; with them, they ship.

## Component diagram

```
┌──────────────────────────────────────────────────────────────────────┐
│                             Syndicate                                │
│                                                                      │
│   User / Operator                                                    │
│          │                                                           │
│          ▼                                                           │
│    [Gateway] ──▶ [Session & Routing]                                 │
│                        │                                             │
│                        ▼                                             │
│                 [Orchestrator]                                       │
│                        │                                             │
│        ┌───────────────┼────────────────┐                            │
│        ▼               ▼                ▼                            │
│ [Permission     [Handoff          [Agent Registry]                   │
│  Plane]          Protocol]        └── agent A  → [Runtime A]         │
│                                   └── agent B  → [Runtime B]         │
│                                   └── agent C  → [Runtime C]         │
│                                                                      │
│    ↓            ↓              ↓              ↓                      │
│ [Visibility]   [Recovery    [Audit &      [Eval &                    │
│  Layer]         Paths]       Observ.]      Regression]               │
│                                                                      │
│   ↕ Memory (tenant-scoped)  ↕ MCP tool plane                         │
│   ↕ Trace store             ↕ Human escalation channels              │
└──────────────────────────────────────────────────────────────────────┘
```

## The ten architectural commitments

1. **Gateway as sole entry.** All user/agent traffic traverses the gateway for authn, session scoping, and rate control. See [blocks/01-gateway-router.md](blocks/01-gateway-router.md).
2. **Semantic Permission Plane.** Operations × data × conditions, per Adaline. Not RBAC. See [blocks/02-permission-plane.md](blocks/02-permission-plane.md).
3. **Explicit Handoff Protocol.** Every inter-agent handoff is a typed message with a transferred-context schema and an authority transition clause. See [blocks/03-handoff-protocol.md](blocks/03-handoff-protocol.md).
4. **Visibility Layer.** Every active agent's current state is user-visible with a <1s freshness SLO. See [blocks/04-visibility-layer.md](blocks/04-visibility-layer.md).
5. **Named Recovery Paths.** Every action declares its retry / fallback / escalation paths; silent failure is forbidden. See [blocks/05-recovery-paths.md](blocks/05-recovery-paths.md).
6. **Agent Registry.** Agents are first-class registered objects (name, capabilities, scope, policy). Not ad-hoc spawned. See [blocks/06-agent-registry.md](blocks/06-agent-registry.md).
7. **Trace & Evaluation.** Cross-channel trace (per Claw-Eval) + trajectory eval + Pass^k. See [blocks/07-trace-eval.md](blocks/07-trace-eval.md).
8. **Subagent Marketplace (tenant-scoped).** Curated, versioned, signed agent templates for reuse; no wild-west skills. See [blocks/08-subagent-marketplace.md](blocks/08-subagent-marketplace.md).
9. **Human Escalation as first class.** Well-defined pause/resume semantics for HITL; not bolted on. See [blocks/09-human-escalation.md](blocks/09-human-escalation.md).
10. **Memory with provenance.** Cross-agent memory has provenance per entry (which agent, when, why), so Cognition's context-sharing principle can be implemented without context rot. See [blocks/10-memory-provenance.md](blocks/10-memory-provenance.md).

## Data flow for a typical multi-agent workflow

1. User sends a task; Gateway authenticates and creates a session.
2. Orchestrator picks a primary agent from the Agent Registry based on task class.
3. Primary agent begins execution; every proposed action passes through the Permission Plane.
4. When the primary needs specialized work (research, drafting, data-pulling), it issues a **Handoff** to a secondary agent per the Handoff Protocol. Context + authority transition explicit.
5. Visibility Layer publishes current state continuously: "Agent A is drafting", "Agent B is awaiting approval on action X".
6. On any failure, Recovery Paths fire in named order: retry → alternate agent → simpler workflow → human escalation.
7. Trace (decisions, handoffs, permission denials, escalations) is captured; evaluation suite scores the trajectory.

## What distinguishes Syndicate from peer frameworks

- **Permissions are semantic and gate every action.** Other frameworks allow/deny tool access; Syndicate evaluates operation × data × condition.
- **Handoffs are typed artifacts with schema, not free-text messages.** Preserves context, enables integrity audits.
- **Visibility is a product feature, not a log.** Users can see what any agent is doing right now.
- **Recovery is declared up-front, not improvised.** Every action has named fallbacks.
- **Memory carries provenance.** Cognition's "share context" becomes tractable without the rot that shared free-form context normally brings.

## Non-goals

- Not a research agent → [Atlas-Research](../atlas-research/architecture.md).
- Not a coding agent → [Orion-Code](../orion-code/architecture.md).
- Not a production ops agent → [Aegis-Ops](../aegis-ops/architecture.md).
- Not a voice agent → [Harmony-Voice](../harmony-voice/architecture.md).
- Not a replacement for individual agent runtimes — Syndicate *hosts* agents built on those runtimes.

## Cross-references

- Trade-offs: [architecture-tradeoff.md](architecture-tradeoff.md).
- Interfaces / scaling / SLOs: [system-design.md](system-design.md).
- Individual components: [`blocks/`](blocks/).
- Research base: [Product Control Plane](../../research/harness-engineering/41-product-control-plane.md), [Don't Build Multi-Agents (Cognition)](../../research/harness-engineering/02-subagent-delegation.md#references), [Claw-Eval](../../research/harness-engineering/38-claw-eval.md), [MetaGPT](../../research/harness-engineering/20-metagpt-role-based-workflows.md), [Deep Agents](../../research/harness-engineering/42-langchain-deep-agents.md).

## Status

Design specification, April 2026. Not yet implemented. Target environments: enterprise-hosted platform integrating multiple first-party or vendor agents.
