"""Syndicate: multi-agent orchestration platform.

Building blocks:
    - AgentRegistry: registered-agent catalog
    - PermissionPlane: semantic policy decisions
    - HandoffProtocol: typed inter-agent handoffs
    - Orchestrator: drives a workflow end-to-end
"""
from __future__ import annotations

from .handoff import Handoff, HandoffProtocol
from .orchestrator import Orchestrator, WorkflowResult
from .permission_plane import Decision, PermissionPlane, Rule
from .registry import AgentRecord, AgentRegistry
from .workflow import Step, StepStatus, Workflow

__all__ = [
    "AgentRecord",
    "AgentRegistry",
    "Decision",
    "Handoff",
    "HandoffProtocol",
    "Orchestrator",
    "PermissionPlane",
    "Rule",
    "Step",
    "StepStatus",
    "Workflow",
    "WorkflowResult",
]
