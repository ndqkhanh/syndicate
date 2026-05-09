"""Workflow/Step data classes."""
from __future__ import annotations

import enum
import uuid
from dataclasses import dataclass, field
from typing import Any


class StepStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    ALLOWED = "allowed"
    ASKED = "asked"
    DENIED = "denied"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class Step:
    id: str
    agent: str
    operation: str
    target: str = "*"
    input: dict[str, Any] = field(default_factory=dict)
    status: StepStatus = StepStatus.PENDING
    result: dict[str, Any] = field(default_factory=dict)
    reason: str = ""


@dataclass
class Workflow:
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    task: str = ""
    steps: list[Step] = field(default_factory=list)
