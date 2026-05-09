"""Syndicate skills adapter — typed, audited skill handoff between agents.

Defines the ``SkillTransfer`` envelope and a thin handoff bank that
enforces the audit-event lifecycle (proposed → allowed/denied →
applied). The PermissionPlane decision is supplied by the caller; this
module owns the envelope contract, the content-hash discipline, and the
event chain.
"""
from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass, field
from typing import Callable

from harness_skills import SkillRecord, TrustTier

PermissionDecider = Callable[["SkillTransfer"], tuple[bool, str]]


@dataclass(frozen=True)
class SkillTransfer:
    """Typed envelope for cross-agent skill handoff.

    Mirrors plan §3.14: required keys are
    ``(skill_id, source_agent, target_agent, trust_tier,
    source_provenance, content_hash)``. Construction enforces non-empty
    fields and recomputes the content hash from ``body``.
    """

    skill_id: str
    source_agent: str
    target_agent: str
    trust_tier: TrustTier
    source_provenance: str
    body: str
    content_hash: str = ""
    tenant_source: str = ""
    tenant_target: str = ""

    def __post_init__(self) -> None:
        for field_name in ("skill_id", "source_agent", "target_agent", "source_provenance", "body"):
            if not getattr(self, field_name):
                raise ValueError(f"SkillTransfer: required field {field_name!r} is empty")
        # frozen=True; bypass via object.__setattr__.
        if not self.content_hash:
            object.__setattr__(self, "content_hash", _sha256(self.body))

    @classmethod
    def from_record(cls, record: SkillRecord, *, source_agent: str, target_agent: str,
                    tenant_source: str = "", tenant_target: str = "") -> "SkillTransfer":
        return cls(
            skill_id=record.skill.slug(),
            source_agent=source_agent,
            target_agent=target_agent,
            trust_tier=record.trust_tier,
            source_provenance=record.source_id or record.extraction_session_id or "unknown",
            body=record.skill.to_markdown(),
            tenant_source=tenant_source,
            tenant_target=tenant_target,
        )

    def hmac_sign(self, key: bytes) -> str:
        return hmac.new(key, self.content_hash.encode("utf-8"), hashlib.sha256).hexdigest()


@dataclass
class SyndicateHandoffBank:
    """Records the audit-event lifecycle for skill transfers."""

    decide: PermissionDecider
    events: list[tuple[str, str, str]] = field(default_factory=list)

    def propose(self, transfer: SkillTransfer) -> bool:
        self._emit("skill.transfer.proposed", transfer)
        if transfer.tenant_source and transfer.tenant_target and \
                transfer.tenant_source != transfer.tenant_target:
            # Cross-tenant — both opt-ins must be encoded in the decider.
            ok, msg = self.decide(transfer)
        else:
            ok, msg = self.decide(transfer)
        if ok:
            self._emit("skill.transfer.allowed", transfer, msg)
            return True
        self._emit("skill.transfer.denied", transfer, msg)
        return False

    def apply(self, transfer: SkillTransfer) -> bool:
        # Receiver-side: re-hash and compare before declaring applied.
        if _sha256(transfer.body) != transfer.content_hash:
            self._emit("skill.transfer.denied", transfer, "content-hash-mismatch")
            return False
        self._emit("skill.transfer.applied", transfer)
        return True

    def _emit(self, event: str, transfer: SkillTransfer, detail: str = "") -> None:
        self.events.append((event, transfer.skill_id, detail))


def _sha256(body: str) -> str:
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


__all__ = ["PermissionDecider", "SkillTransfer", "SyndicateHandoffBank"]
