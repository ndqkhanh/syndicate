"""Semantic permission plane — operation × target × condition."""
from __future__ import annotations

import enum
import fnmatch
from dataclasses import dataclass, field
from typing import Any, Callable, Optional


class Decision(str, enum.Enum):
    ALLOW = "allow"
    ASK = "ask"
    DENY = "deny"


@dataclass
class Rule:
    id: str
    operation: str           # fnmatch on operation
    target: str = "*"        # fnmatch on target string
    decision: Decision = Decision.ASK
    condition: Optional[Callable[[dict[str, Any]], bool]] = None
    note: str = ""


@dataclass
class PolicyDecision:
    decision: Decision
    rule_id: str
    reason: str = ""


def _match(rule: Rule, operation: str, target: str, context: dict[str, Any]) -> bool:
    if not fnmatch.fnmatchcase(operation, rule.operation):
        return False
    if not fnmatch.fnmatchcase(target, rule.target):
        return False
    if rule.condition is not None:
        try:
            return bool(rule.condition(context))
        except Exception:  # noqa: BLE001
            return False
    return True


@dataclass
class PermissionPlane:
    rules: list[Rule] = field(default_factory=list)

    def evaluate(
        self,
        operation: str,
        *,
        target: str = "*",
        context: Optional[dict[str, Any]] = None,
    ) -> PolicyDecision:
        ctx = context or {}

        # Deny rules always win
        for r in self.rules:
            if r.decision == Decision.DENY and _match(r, operation, target, ctx):
                return PolicyDecision(
                    decision=Decision.DENY,
                    rule_id=r.id,
                    reason=f"denied by rule {r.id!r}: {r.note}",
                )
        # First matching non-deny rule
        for r in self.rules:
            if _match(r, operation, target, ctx):
                return PolicyDecision(
                    decision=r.decision,
                    rule_id=r.id,
                    reason=f"matched rule {r.id!r}: {r.note}",
                )
        # Default-ask for unmatched (fail-safer)
        return PolicyDecision(
            decision=Decision.ASK,
            rule_id="__default_ask__",
            reason="no rule matched; default-ask",
        )
