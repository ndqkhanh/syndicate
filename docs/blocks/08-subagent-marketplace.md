# Syndicate Block 08 — Subagent Marketplace (tenant-scoped)

## Responsibility

Provide a curated, versioned, signed library of agent templates that can be reused across a tenant's workflows. Starting tenant-scoped to avoid the supply-chain and governance issues of open marketplaces.

## Why tenant-scoped in v1

Open marketplaces reproduce npm's problems plus agent-specific ones: agents are executable trust surfaces; a malicious agent template is worse than a malicious library because it can inherit tenant-wide authority.

Tenant-scoped means every template in circulation has passed the tenant's own review. Federation with trusted external publishers is a post-v1 path with strong signing + staged ingest.

## Template format

A marketplace entry is a **template** (not an instance):

```yaml
apiVersion: syndicate/v1
kind: AgentTemplate
metadata:
  name: "research-lite"
  version: "1.3.0"
  publisher: "platform-team@acme"
spec:
  description: |
    Compact research agent for quick lookups. Suitable for FAQ-style queries.
    Not recommended for >30-minute investigations; use research-agent for those.
  base_image: "ghcr.io/acme/research-lite:1.3.0"
  base_image_digest: "sha256:abc..."    # pinned
  default_manifest:                      # becomes Agent manifest at install
    capabilities: ["research.lookup"]
    tool_allowlist: ["mcp__web__search","web_fetch"]
    resource_limits: {max_steps: 20, max_cost_usd: 0.50}
  sample_eval_scores:                    # from publisher's eval
    pass_at_1: 0.91
    pass_cubed: 0.82
  signature: "ed25519:..."
```

Templates are not runtime objects; they are *deployed* into the Agent Registry as tenant-specific instances.

## Deployment flow

1. Tenant browses marketplace (UI or API).
2. Tenant operator picks a template, optionally customizes the manifest (narrow tool allowlist, bind to a tenant-specific policy).
3. Platform creates a new AgentRecord in the registry from the template.
4. CI re-runs evaluation against the tenant's regression suite.
5. On pass: agent is live.

## Curation

- **Submission review.** Every marketplace entry goes through a platform review: eval pass, security scan, manifest validation.
- **Community publisher trust.** Publishers accumulate a reputation; low-rep publishers' entries get deeper review.
- **Revocation.** Platform can revoke a template post-publish if incidents surface; deployed instances get quarantined per the registry's revocation flow.

## Discovery

Templates are tagged by:

- Capability class (research, coding, analysis, ops).
- Model tier compatibility (haiku-class / sonnet-class / opus-class).
- Evaluation score bracket.
- Publisher reputation.

## Updates

When a template version updates:

- Tenants who deployed the prior version see an upgrade prompt with changelog + new eval scores.
- Upgrades are opt-in (no auto-upgrade into active workflows).
- Old version remains installable until deprecated by publisher.

## Federation (post-v1)

Opt-in per tenant:

- Trusted external publishers (e.g., well-known labs, vendors).
- Publisher identity verified via cryptographic attestation.
- Templates from federated sources are installable with additional review gates.

## Failure modes

| Mode | Defense |
|---|---|
| Malicious template slips review | Platform review + CI + tenant re-eval |
| Template-manifest tampering | Signed manifests; signature verified at install |
| Dependency drift (base image) | Image digest pinning; re-scan on deploy |
| Template eval scores inflated | Tenant re-runs eval on install |
| Upgrade breaks live workflows | Upgrades never auto-applied to active workflows |

## Metrics

- `marketplace.template_count`
- `marketplace.installs_per_template`
- `marketplace.revocation_count` (should be rare)
- `marketplace.install_eval_delta` (publisher vs tenant re-eval)
- `marketplace.federation_count` (post-v1)
