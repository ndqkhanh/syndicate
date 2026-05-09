"""Typed handoff protocol — structured transfer of context between agents.

Every handoff has:
  - kind: a registered handoff class (e.g., "research-to-synthesis")
  - context: dict matching the class's schema (validated)
  - provenance: from_agent, to_agent, reason

The receiving agent receives ``Handoff.context`` only — not the sender's full
transcript. This is the middle path between Cognition's "share everything" and
naive chat-style multi-agent communication.
"""
from __future__ import annotations

import hashlib
import json
import time
import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Handoff:
    from_agent: str
    to_agent: str
    kind: str                     # e.g. "research-to-synthesis"
    context: dict[str, Any]
    reason: str = ""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    timestamp: float = field(default_factory=time.time)
    signature: str = ""

    def payload(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "from_agent": self.from_agent,
            "to_agent": self.to_agent,
            "kind": self.kind,
            "context": self.context,
            "reason": self.reason,
            "timestamp": self.timestamp,
        }


class HandoffProtocol:
    """Schema registry + validator + in-memory signer for handoffs."""

    def __init__(self, signing_key: str = "dev-only-insecure-key-change-me") -> None:
        self._schemas: dict[str, set[str]] = {}
        self._signing_key = signing_key.encode("utf-8")
        self._log: list[Handoff] = []

    def register_class(self, kind: str, required_keys: set[str]) -> None:
        """Register a handoff kind with the set of required context keys."""
        if kind in self._schemas:
            raise ValueError(f"handoff kind {kind!r} already registered")
        self._schemas[kind] = set(required_keys)

    def classes(self) -> list[str]:
        return sorted(self._schemas)

    def propose(
        self,
        *,
        from_agent: str,
        to_agent: str,
        kind: str,
        context: dict[str, Any],
        reason: str = "",
    ) -> Handoff:
        if kind not in self._schemas:
            raise ValueError(f"unknown handoff kind: {kind!r}")
        required = self._schemas[kind]
        missing = required - context.keys()
        if missing:
            raise ValueError(
                f"handoff {kind!r} missing required context keys: {sorted(missing)}"
            )
        handoff = Handoff(
            from_agent=from_agent,
            to_agent=to_agent,
            kind=kind,
            context=dict(context),
            reason=reason,
        )
        handoff.signature = self._sign(handoff)
        self._log.append(handoff)
        return handoff

    def verify(self, handoff: Handoff) -> bool:
        return handoff.signature == self._sign(handoff)

    def log(self) -> list[Handoff]:
        return list(self._log)

    def _sign(self, handoff: Handoff) -> str:
        body = json.dumps(handoff.payload(), sort_keys=True, default=str)
        h = hashlib.sha256()
        h.update(self._signing_key)
        h.update(b"|")
        h.update(body.encode("utf-8"))
        return h.hexdigest()
