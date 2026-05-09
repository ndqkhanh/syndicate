"""Orchestrator: drives a workflow through registry + permission plane + handoff."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Optional

from .handoff import HandoffProtocol
from .permission_plane import Decision, PermissionPlane
from .registry import AgentRegistry
from .workflow import Step, StepStatus, Workflow


ApprovalFn = Callable[[Step], bool]


def _auto_approve(_step: Step) -> bool:
    return True


@dataclass
class WorkflowResult:
    workflow: Workflow
    completed: bool
    denied_count: int = 0
    asked_count: int = 0

    @property
    def summary(self) -> str:
        status_counts: dict[str, int] = {}
        for step in self.workflow.steps:
            status_counts[step.status.value] = status_counts.get(step.status.value, 0) + 1
        return ", ".join(f"{k}={v}" for k, v in status_counts.items())


@dataclass
class Orchestrator:
    registry: AgentRegistry
    plane: PermissionPlane
    protocol: HandoffProtocol
    approval: ApprovalFn = field(default=_auto_approve)
    visibility: list[dict] = field(default_factory=list)  # append-only event log

    def run(self, workflow: Workflow) -> WorkflowResult:
        denied = 0
        asked = 0
        for step in workflow.steps:
            self._emit("step.start", workflow, step)
            decision = self.plane.evaluate(
                step.operation,
                target=step.target,
                context={"input": step.input, "agent": step.agent},
            )

            if decision.decision == Decision.DENY:
                step.status = StepStatus.DENIED
                step.reason = decision.reason
                denied += 1
                self._emit("step.denied", workflow, step)
                break

            if decision.decision == Decision.ASK:
                asked += 1
                step.status = StepStatus.ASKED
                if not self.approval(step):
                    step.reason = "asked and rejected"
                    self._emit("step.rejected", workflow, step)
                    break
                step.reason = "asked and approved"

            # Execute via the agent
            agent = self.registry.get(step.agent)
            if agent is None:
                step.status = StepStatus.FAILED
                step.reason = f"unknown agent: {step.agent}"
                self._emit("step.failed", workflow, step)
                break

            step.status = StepStatus.RUNNING
            try:
                step.result = agent.handle(step.input)
                step.status = StepStatus.COMPLETED
                self._emit("step.completed", workflow, step)
            except Exception as e:  # noqa: BLE001
                step.status = StepStatus.FAILED
                step.reason = f"{type(e).__name__}: {e}"
                self._emit("step.failed", workflow, step)
                break

        completed = all(s.status == StepStatus.COMPLETED for s in workflow.steps)
        return WorkflowResult(
            workflow=workflow,
            completed=completed,
            denied_count=denied,
            asked_count=asked,
        )

    # -- visibility event emission ----------------------------------------------

    def _emit(self, event: str, workflow: Workflow, step: Step) -> None:
        self.visibility.append(
            {
                "event": event,
                "workflow_id": workflow.id,
                "step_id": step.id,
                "agent": step.agent,
                "operation": step.operation,
                "status": step.status.value,
            }
        )
