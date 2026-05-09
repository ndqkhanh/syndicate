---
name: 'permission-aware-handoff'
description: 'Transfer a skill from one agent to another only through a typed, HMAC-signed envelope that the PermissionPlane has authorised.'
version: '0.1.0'
triggers: ['handoff', 'transfer', 'share']
tags: ['permission', 'audit', 'transport']
---

# Goal
Move a skill across agent boundaries inside an envelope that carries
its provenance, content hash, and trust tier, and that has been
authorised by the PermissionPlane.

# Constraints & Style
- A `SkillTransfer` envelope must carry `(skill_id, source_agent,
  target_agent, trust_tier, source_provenance, content_hash)`; missing
  any field rejects the transfer.
- Envelope content-hash MUST be recomputed at the receiving end and
  matched against the envelope before applying.
- Visibility events `skill.transfer.proposed`, `skill.transfer.allowed`,
  `skill.transfer.denied`, `skill.transfer.applied` are emitted on every
  state transition — the audit chain must be unbroken.
- Bright-line: `BL-SYNDICATE-SKILL-CROSS-TENANT` — cross-tenant transfer
  requires both tenants' explicit opt-in.

# Workflow
1. Build the envelope; refuse if any required field is empty.
2. Compute `content_hash = sha256(SKILL.md body)`; populate envelope.
3. Emit `skill.transfer.proposed`.
4. Submit envelope to the PermissionPlane; the rule template is
   `operation=skill_transfer × target=<target_agent> × condition=<scope_check>`.
5. On allow, emit `skill.transfer.allowed`; on deny, emit `denied` with
   the matched-rule id and stop.
6. Receiver re-hashes the body, compares to envelope, applies on match,
   and emits `skill.transfer.applied`.
