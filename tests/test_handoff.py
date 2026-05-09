import pytest
from syndicate.handoff import HandoffProtocol


def _protocol() -> HandoffProtocol:
    p = HandoffProtocol(signing_key="test-key")
    p.register_class("research-to-writing", {"topic", "evidence"})
    return p


def test_register_and_list_classes():
    p = _protocol()
    assert "research-to-writing" in p.classes()


def test_register_rejects_duplicate():
    p = _protocol()
    with pytest.raises(ValueError, match="already registered"):
        p.register_class("research-to-writing", {"x"})


def test_propose_validates_schema():
    p = _protocol()
    with pytest.raises(ValueError, match="missing required context keys"):
        p.propose(
            from_agent="a", to_agent="b", kind="research-to-writing",
            context={"topic": "x"},  # missing "evidence"
        )


def test_propose_unknown_kind_rejected():
    p = _protocol()
    with pytest.raises(ValueError, match="unknown handoff kind"):
        p.propose(from_agent="a", to_agent="b", kind="does-not-exist", context={})


def test_propose_signs_and_verifies():
    p = _protocol()
    h = p.propose(
        from_agent="a",
        to_agent="b",
        kind="research-to-writing",
        context={"topic": "t", "evidence": ["e1"]},
        reason="test",
    )
    assert h.signature
    assert p.verify(h) is True


def test_tampering_breaks_signature():
    p = _protocol()
    h = p.propose(
        from_agent="a",
        to_agent="b",
        kind="research-to-writing",
        context={"topic": "t", "evidence": ["e1"]},
    )
    h.context["topic"] = "tampered"
    assert p.verify(h) is False


def test_log_captures_history():
    p = _protocol()
    p.propose(from_agent="a", to_agent="b", kind="research-to-writing",
              context={"topic": "x", "evidence": []})
    p.propose(from_agent="a", to_agent="b", kind="research-to-writing",
              context={"topic": "y", "evidence": []})
    assert len(p.log()) == 2
