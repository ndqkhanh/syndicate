"""FastAPI surface for Syndicate."""
from __future__ import annotations

import os
from threading import Lock
from typing import Any, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .handoff import HandoffProtocol
from .orchestrator import Orchestrator
from .permission_plane import Decision, PermissionPlane, Rule
from .registry import AgentRecord, AgentRegistry
from .workflow import Step, Workflow

app = FastAPI(
    title="Syndicate",
    description="Multi-agent platform: registry + permission plane + handoff protocol + orchestrator.",
    version="0.1.0",
)


def _bootstrap() -> Orchestrator:
    """Build a demo orchestrator with a couple of registered agents."""
    registry = AgentRegistry()
    registry.register(
        AgentRecord(
            name="research-agent",
            capabilities=["research.survey"],
            handler=lambda ctx: {
                "evidence": ["mock evidence 1", "mock evidence 2"],
                "topic": ctx.get("topic", ""),
            },
        )
    )
    registry.register(
        AgentRecord(
            name="writer-agent",
            capabilities=["writing.draft"],
            handler=lambda ctx: {
                "draft": f"Draft based on {len(ctx.get('evidence', []))} evidence items.",
            },
        )
    )
    plane = PermissionPlane(
        rules=[
            Rule(id="auto-research", operation="research.*", decision=Decision.ALLOW,
                 note="research auto-allowed"),
            Rule(id="auto-write", operation="writing.*", decision=Decision.ALLOW,
                 note="writing auto-allowed"),
            Rule(id="deny-external-publish", operation="publish.external",
                 decision=Decision.DENY, note="external publish forbidden"),
        ]
    )
    protocol = HandoffProtocol(
        signing_key=os.environ.get("SYNDICATE_SIGNING_KEY", "dev-only-insecure-key-change-me")
    )
    protocol.register_class("research-to-writing", {"topic", "evidence"})
    return Orchestrator(registry=registry, plane=plane, protocol=protocol)


_lock = Lock()
_orchestrator = _bootstrap()


class StepSpec(BaseModel):
    id: str = Field(..., min_length=1)
    agent: str
    operation: str
    target: str = "*"
    input: dict[str, Any] = Field(default_factory=dict)


class WorkflowRequest(BaseModel):
    task: str
    steps: list[StepSpec] = Field(..., min_length=1)


class StepSummary(BaseModel):
    id: str
    agent: str
    operation: str
    status: str
    reason: str = ""
    result: dict = {}


class WorkflowResponse(BaseModel):
    workflow_id: str
    completed: bool
    denied_count: int
    asked_count: int
    summary: str
    steps: list[StepSummary]


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok", "service": "syndicate"}


@app.get("/v1/agents")
def list_agents() -> dict:
    agents = [
        {"name": a, "capabilities": _orchestrator.registry.get(a).capabilities}  # type: ignore[union-attr]
        for a in _orchestrator.registry.names()
    ]
    return {"agents": agents}


@app.post("/v1/workflows", response_model=WorkflowResponse)
def create_workflow(req: WorkflowRequest) -> WorkflowResponse:
    steps: list[Step] = []
    for s in req.steps:
        if _orchestrator.registry.get(s.agent) is None:
            raise HTTPException(status_code=404, detail=f"unknown agent: {s.agent}")
        steps.append(
            Step(
                id=s.id,
                agent=s.agent,
                operation=s.operation,
                target=s.target,
                input=s.input,
            )
        )

    with _lock:
        result = _orchestrator.run(Workflow(task=req.task, steps=steps))

    return WorkflowResponse(
        workflow_id=result.workflow.id,
        completed=result.completed,
        denied_count=result.denied_count,
        asked_count=result.asked_count,
        summary=result.summary,
        steps=[
            StepSummary(
                id=s.id,
                agent=s.agent,
                operation=s.operation,
                status=s.status.value,
                reason=s.reason,
                result=s.result,
            )
            for s in result.workflow.steps
        ],
    )


@app.get("/v1/visibility")
def visibility(limit: int = 100) -> dict:
    events = _orchestrator.visibility[-limit:]
    return {"count": len(events), "events": events}


@app.get("/v1/handoffs")
def handoff_classes() -> dict:
    return {"classes": _orchestrator.protocol.classes()}
