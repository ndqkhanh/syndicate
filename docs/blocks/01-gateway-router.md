# Syndicate Block 01 — Gateway & Router

## Responsibility

Single entry point for all client traffic. Authenticates principals, scopes sessions to tenants, routes to the right orchestrator instance, and enforces rate / quota / admission controls.

## Position in the system

The gateway is the only public surface. Agents, the orchestrator, the visibility layer, and internal services are unreachable except through the gateway (or via tenant-internal networking for operator tooling).

## Responsibilities

1. **Authentication.** API keys, OAuth, mTLS, or SSO per tenant. Agent-to-agent traffic uses signed manifests + mutual auth.
2. **Tenant scoping.** Every request carries a tenant ID, resolved from the authenticated principal. No cross-tenant traffic is possible at this layer.
3. **Routing.** New workflows land on an orchestrator shard; existing workflow requests route to the shard owning the session (sticky routing with failover).
4. **Rate limiting.** Per-tenant, per-principal, per-endpoint limits. Noisy neighbors cannot starve others.
5. **Admission control.** If platform capacity is saturated, new workflow creation queues or refuses; active workflows are never interrupted by admission.
6. **Request validation.** Input schemas validated; unknown fields rejected.
7. **Observability injection.** Every request gets a trace ID, attribution tags, a correlation ID for downstream spans.

## API shape

```
POST /v1/workflows                (create)
GET  /v1/workflows/{id}
GET  /v1/workflows/{id}/visibility
POST /v1/workflows/{id}/approve/{step_id}
POST /v1/workflows/{id}/interrupt
GET  /v1/workflows/{id}/trace

POST /v1/agents                    (register signed manifest)
GET  /v1/agents
GET  /v1/agents/{id}/evaluations
```

Plus the per-tenant operational endpoints for policy tests, registry management, etc.

## Authn / Authz model

- **API key / OAuth token** → principal → tenant.
- Principal has scopes encoded in the token (user, operator, agent).
- Authorization at endpoint granularity enforced at the gateway (coarse). Fine-grained decisions (can agent A initiate workflow of type X?) are the Permission Plane's job.

## Rate limits / quotas

Per-tenant defaults:

- 1000 requests/min per principal.
- 50 concurrent workflows per tenant.
- Per-agent concurrency cap (from manifest).

Override per contract.

## Admission control

- Monitors orchestrator health (p95 latency, active workflows).
- When degraded, new workflow creation returns `503 Retry-After`, not queued silently. Visibility into the degradation.
- Active workflows are never throttled at the gateway (their LLM calls are subject to provider-side limits).

## Failure handling

| Failure | Response |
|---|---|
| Authn backend down | Fail-closed; cached tokens honored briefly |
| Orchestrator shard unreachable | Reroute with backoff; workflows pinned to a shard attempt recovery from state |
| Rate limit tripped | Clear 429 with `Retry-After`; logged per principal |
| Malformed request | 400 with structured error; not logged verbatim (PII risk) |
| DDoS | Standard cloud protections + per-IP early-reject |

## Security

- **TLS pinning** for agent-to-agent traffic.
- **Mutual TLS** on internal gateway-to-service calls.
- **Input redaction** on logs (no request bodies to logs by default).
- **Supply-chain audit** (per arXiv:2604.08407): gateway logs any call to upstream LLM providers for transparency-log reconciliation.

## Metrics

- `gateway.requests` by endpoint, per tenant
- `gateway.authn_failures`
- `gateway.rate_limit_trips`
- `gateway.admission_refusals`
- `gateway.routing_failures`
- `gateway.latency_ms` p95 per endpoint
- `gateway.shard_rebalance_events`
