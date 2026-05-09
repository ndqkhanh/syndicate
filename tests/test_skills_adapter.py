"""Syndicate skills-adapter smoke test — handoff envelope + audit chain."""
from __future__ import annotations

import pytest
from harness_skills import Skill, SkillRecord, TrustTier
from syndicate.skills_adapter import SkillTransfer, SyndicateHandoffBank


def _record() -> SkillRecord:
    return SkillRecord(
        skill=Skill(name="x", description="x", prompt="body"),
        source_id="src-1",
        trust_tier=TrustTier.T2_AUTO_EXTRACTED,
    ).with_hash()


def test_envelope_requires_non_empty_fields() -> None:
    with pytest.raises(ValueError):
        SkillTransfer(
            skill_id="",
            source_agent="a",
            target_agent="b",
            trust_tier=TrustTier.T2_AUTO_EXTRACTED,
            source_provenance="src",
            body="body",
        )


def test_envelope_computes_content_hash() -> None:
    t = SkillTransfer.from_record(_record(), source_agent="a", target_agent="b")
    assert len(t.content_hash) == 64


def test_audit_chain_on_allow_then_apply() -> None:
    bank = SyndicateHandoffBank(decide=lambda _t: (True, "ok"))
    t = SkillTransfer.from_record(_record(), source_agent="a", target_agent="b")
    assert bank.propose(t) is True
    assert bank.apply(t) is True
    events = [e[0] for e in bank.events]
    assert events == ["skill.transfer.proposed", "skill.transfer.allowed", "skill.transfer.applied"]


def test_audit_chain_on_deny() -> None:
    bank = SyndicateHandoffBank(decide=lambda _t: (False, "scope-mismatch"))
    t = SkillTransfer.from_record(_record(), source_agent="a", target_agent="b")
    assert bank.propose(t) is False
    events = [e[0] for e in bank.events]
    assert events == ["skill.transfer.proposed", "skill.transfer.denied"]


def test_apply_rejects_tampered_body() -> None:
    bank = SyndicateHandoffBank(decide=lambda _t: (True, "ok"))
    t = SkillTransfer.from_record(_record(), source_agent="a", target_agent="b")
    bank.propose(t)
    tampered = SkillTransfer(
        skill_id=t.skill_id,
        source_agent=t.source_agent,
        target_agent=t.target_agent,
        trust_tier=t.trust_tier,
        source_provenance=t.source_provenance,
        body="DIFFERENT BODY",
        content_hash=t.content_hash,    # claim original hash
        tenant_source=t.tenant_source,
        tenant_target=t.tenant_target,
    )
    assert bank.apply(tampered) is False
    assert any(e[2] == "content-hash-mismatch" for e in bank.events)


def test_hmac_sign_is_deterministic() -> None:
    t = SkillTransfer.from_record(_record(), source_agent="a", target_agent="b")
    assert t.hmac_sign(b"key") == t.hmac_sign(b"key")
