# Syndicate — Architecture Trade-offs

## Trade-off 1: Control-plane-first vs agent-capability-first

**Chosen:** Ship the control plane (permissions, handoffs, visibility, recovery) as the primary product; agents plug into it.

**Alternative:** Ship richer agent capabilities; control plane as an after-thought.

**Why:** Adaline Labs' 1-in-10 observation: capability isn't the binding constraint. Governance is. Systems with excellent agents and weak control planes fail to ship; systems with modest agents and strong control planes get to production.

**Cost:** Platform seems "thin" on demos (agents are the thrilling part). Mitigated by: the control plane is the reusability story, not the agents.

## Trade-off 2: Semantic permissions vs RBAC

**Chosen:** Semantic (operation × data × conditions) policies.

**Alternative:** Classic role/tool allowlists.

**Why:** Same reasoning as [Aegis-Ops](../aegis-ops/architecture-tradeoff.md). Multi-agent systems magnify the problem: an agent "permitted to refund" is a blunt instrument. "Permitted to refund orders <$50, <30 days, not flagged fraud" is actually correct.

**Cost:** Policy authoring complexity. Mitigated by templates, linters, and staged rollout.

## Trade-off 3: Typed handoff schemas vs free-form agent chat

**Chosen:** Every handoff is a typed message with a schema and an authority clause.

**Alternative:** Agents talk in natural language.

**Why:** Cognition's "Don't Build Multi-Agents" post is correct that naive multi-agent chat produces incoherent results, *but* the prescription to share full context doesn't scale. Typed handoffs are the middle path: agents share exactly the information they must, in a form the receiver can audit.

**Cost:** Schema authoring overhead + enforcement. Worth it; handoff loss is the dominant failure mode in multi-agent systems.

## Trade-off 4: First-class visibility vs log-based

**Chosen:** Visibility is a live product surface with <1s freshness SLO.

**Alternative:** Log-based post-hoc inspection.

**Why:** Users trust systems they can see. Multi-agent systems in particular feel opaque — five agents doing something somewhere. Live visibility is load-bearing for adoption.

**Cost:** Always-on broadcast + UI work. Mitigated by event-sourced architecture where visibility is a consumer of the primary trace stream.

## Trade-off 5: Pre-declared recovery paths vs ad-hoc error handling

**Chosen:** Every action must name at least one recovery path before it's permitted to run. "Throw exception" is not a recovery path.

**Alternative:** Catch exceptions; figure it out on the fly.

**Why:** Silent failures are the second-most-common way multi-agent systems disappoint users (first being wrong handoffs). Pre-declaration forces designers to think about failure up-front.

**Cost:** Designer work to name paths. Mitigated by a library of standard paths (retry-with-backoff, alternate-agent, simpler-workflow, human-escalation).

## Trade-off 6: Agent Registry vs free spawning

**Chosen:** Agents are registered first-class objects with signed manifests, versions, capabilities, policies.

**Alternative:** Any piece of code can become an agent; spawn freely.

**Why:** Supply-chain hygiene (arXiv:2604.08407). A random "agent" inside a multi-agent system is indistinguishable from a supply-chain attack at runtime. Registration gives a denied default + an audit trail.

**Cost:** Extra friction to register a new agent. Mitigated by tenant-managed registries with easy promotion paths.

## Trade-off 7: Tenant-scoped marketplace vs open marketplace

**Chosen:** Tenant-scoped curated marketplace for shared agent templates in v1.

**Alternative:** Global marketplace à la npm.

**Why:** Same supply-chain reasoning. npm-style marketplaces for agents reproduce every problem npm has, plus new ones (agents are executable trust surfaces). Tenant-scoped gives flexibility without opening the front door.

**Cost:** Slower template ecosystem. Post-v1: opt-in federation with trusted publishers.

## Trade-off 8: Cross-agent memory with provenance vs isolated context per agent

**Chosen:** Shared memory is allowed, but every entry carries provenance (which agent wrote it, when, why, with what permission).

**Alternative A:** No shared memory (strict Cognition-style).
**Alternative B:** Shared free-form memory (easy to implement, hard to audit).

**Why:** Strict no-share hurts coherence on tasks that need it. Free-form share rots like any shared context. Provenance-tagged shared memory gives the benefits without the rot — receiving agents can filter by age, source, permission.

**Cost:** Schema + discipline overhead. Worth it because multi-agent memory without provenance is unobservable.

## Trade-off 9: Centralized orchestrator vs peer-to-peer

**Chosen:** Central orchestrator with sidecar agents.

**Alternative:** Peer-to-peer mesh with protocol-based coordination.

**Why:** Centralized control is easier to audit, reason about, and secure. The scaling cost is not a real problem at the operational scale Syndicate targets (tens of concurrent agents per tenant, not thousands).

**Cost:** Orchestrator is a single point of failure. Mitigated by standard HA patterns.

## Trade-off 10: Evaluation is mandatory vs optional

**Chosen:** Pass^k regression evaluation runs on every platform change and on new agent registrations. Cannot be disabled in production deployments.

**Alternative:** Optional eval as a feature.

**Why:** In a multi-agent system, a regression in one agent can destroy trust in all of them. Gating releases on eval is the discipline that keeps the platform shippable over time.

**Cost:** Eval infrastructure + ongoing run cost. Amortized across tenants; a platform-level capability.

## Rejected alternatives

- **Agent-to-agent natural language protocol** — too much like "don't build multi-agents." Typed handoffs are the fix.
- **Bring-your-own-policy-engine** — we could adapt to many policy engines, but having one first-party engine keeps semantics crisp.
- **Scheduler-less orchestrator** — too permissive; explicit orchestration is what makes governance tractable.
- **Skip recovery declarations for "simple" actions** — there's no such thing as a simple action in production; every call needs a fallback.

## What breaks outside design envelope

- **Single-agent products.** Syndicate is overkill — use LangChain Deep Agents or one of the other focused harnesses.
- **Ultra-low-latency scenarios.** Harmony-Voice is a better fit; Syndicate's orchestration hops add latency.
- **Research exploration.** For unconstrained research prototyping, AutoGen is more flexible.
- **Customers who refuse to author policies** — Syndicate's value depends on the permission plane being configured. A no-config install defaults to maximally restrictive (everything asks).
