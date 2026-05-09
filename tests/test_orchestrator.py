from syndicate.handoff import HandoffProtocol
from syndicate.orchestrator import Orchestrator
from syndicate.permission_plane import Decision, PermissionPlane, Rule
from syndicate.registry import AgentRecord, AgentRegistry
from syndicate.workflow import Step, StepStatus, Workflow


def _registry():
    r = AgentRegistry()
    r.register(AgentRecord(
        name="research",
        capabilities=["research.survey"],
        handler=lambda ctx: {"evidence": ["e1", "e2"]},
    ))
    r.register(AgentRecord(
        name="writer",
        capabilities=["writing.draft"],
        handler=lambda ctx: {"draft": f"using {len(ctx.get('evidence', []))} items"},
    ))
    return r


def _plane_allow_all():
    return PermissionPlane(
        rules=[Rule(id="allow-all", operation="*", decision=Decision.ALLOW)]
    )


def test_two_step_workflow_completes():
    o = Orchestrator(
        registry=_registry(),
        plane=_plane_allow_all(),
        protocol=HandoffProtocol(),
    )
    wf = Workflow(
        task="research then write",
        steps=[
            Step(id="s1", agent="research", operation="research.survey", input={"topic": "x"}),
            Step(id="s2", agent="writer", operation="writing.draft",
                 input={"evidence": ["e1", "e2"]}),
        ],
    )
    result = o.run(wf)
    assert result.completed
    assert all(s.status == StepStatus.COMPLETED for s in result.workflow.steps)


def test_deny_stops_execution():
    plane = PermissionPlane(
        rules=[
            Rule(id="deny-write", operation="writing.*", decision=Decision.DENY),
            Rule(id="allow-rest", operation="*", decision=Decision.ALLOW),
        ]
    )
    o = Orchestrator(registry=_registry(), plane=plane, protocol=HandoffProtocol())
    wf = Workflow(
        task="x",
        steps=[
            Step(id="s1", agent="research", operation="research.survey"),
            Step(id="s2", agent="writer", operation="writing.draft"),
        ],
    )
    result = o.run(wf)
    assert not result.completed
    assert result.denied_count == 1
    assert result.workflow.steps[1].status == StepStatus.DENIED


def test_asked_and_rejected_stops_execution():
    plane = PermissionPlane(
        rules=[Rule(id="ask-all", operation="*", decision=Decision.ASK)]
    )
    o = Orchestrator(
        registry=_registry(),
        plane=plane,
        protocol=HandoffProtocol(),
        approval=lambda step: False,
    )
    wf = Workflow(
        task="x",
        steps=[Step(id="s1", agent="research", operation="research.survey")],
    )
    result = o.run(wf)
    assert not result.completed
    assert result.workflow.steps[0].status == StepStatus.ASKED
    assert "rejected" in result.workflow.steps[0].reason


def test_unknown_agent_fails_step():
    o = Orchestrator(
        registry=AgentRegistry(),
        plane=_plane_allow_all(),
        protocol=HandoffProtocol(),
    )
    wf = Workflow(
        task="x",
        steps=[Step(id="s1", agent="ghost", operation="research.survey")],
    )
    result = o.run(wf)
    assert not result.completed
    assert result.workflow.steps[0].status == StepStatus.FAILED
    assert "unknown agent" in result.workflow.steps[0].reason


def test_visibility_events_emitted():
    o = Orchestrator(
        registry=_registry(),
        plane=_plane_allow_all(),
        protocol=HandoffProtocol(),
    )
    o.run(Workflow(
        task="x",
        steps=[Step(id="s1", agent="research", operation="research.survey")],
    ))
    events = o.visibility
    assert any(e["event"] == "step.start" for e in events)
    assert any(e["event"] == "step.completed" for e in events)
