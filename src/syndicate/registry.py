"""Agent registry — the catalog of registered agents with capabilities + manifests."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Optional


@dataclass
class AgentRecord:
    """Metadata + handler callable for one registered agent."""

    name: str
    version: str = "0.1.0"
    capabilities: list[str] = field(default_factory=list)
    handler: Optional[Callable[[dict[str, Any]], dict[str, Any]]] = None
    tool_allowlist: list[str] = field(default_factory=list)

    def handle(self, context: dict[str, Any]) -> dict[str, Any]:
        if self.handler is None:
            raise ValueError(f"agent {self.name!r} has no handler")
        return self.handler(context)


class AgentRegistry:
    """In-memory registry. Real deployments persist + sign manifests."""

    def __init__(self) -> None:
        self._by_name: dict[str, AgentRecord] = {}

    def register(self, record: AgentRecord) -> None:
        if not record.name:
            raise ValueError("agent name is required")
        if record.name in self._by_name:
            raise ValueError(f"agent {record.name!r} already registered")
        self._by_name[record.name] = record

    def get(self, name: str) -> Optional[AgentRecord]:
        return self._by_name.get(name)

    def names(self) -> list[str]:
        return sorted(self._by_name)

    def find_by_capability(self, capability: str) -> list[AgentRecord]:
        return [r for r in self._by_name.values() if capability in r.capabilities]
