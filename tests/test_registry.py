import pytest
from syndicate.registry import AgentRecord, AgentRegistry


def test_register_and_get():
    r = AgentRegistry()
    r.register(AgentRecord(name="a", capabilities=["x"], handler=lambda c: {"k": 1}))
    assert r.get("a").capabilities == ["x"]  # type: ignore[union-attr]


def test_register_rejects_empty_name():
    r = AgentRegistry()
    with pytest.raises(ValueError, match="name is required"):
        r.register(AgentRecord(name="", handler=lambda c: {}))


def test_register_rejects_duplicate():
    r = AgentRegistry()
    r.register(AgentRecord(name="a", handler=lambda c: {}))
    with pytest.raises(ValueError, match="already registered"):
        r.register(AgentRecord(name="a", handler=lambda c: {}))


def test_find_by_capability():
    r = AgentRegistry()
    r.register(AgentRecord(name="a", capabilities=["search"], handler=lambda c: {}))
    r.register(AgentRecord(name="b", capabilities=["write"], handler=lambda c: {}))
    hits = r.find_by_capability("search")
    assert [h.name for h in hits] == ["a"]


def test_handle_invokes_callable():
    r = AgentRegistry()
    r.register(AgentRecord(name="a", handler=lambda c: {"echo": c["x"]}))
    result = r.get("a").handle({"x": 42})  # type: ignore[union-attr]
    assert result == {"echo": 42}


def test_handle_without_handler_raises():
    r = AgentRegistry()
    r.register(AgentRecord(name="a"))
    with pytest.raises(ValueError, match="no handler"):
        r.get("a").handle({})  # type: ignore[union-attr]
