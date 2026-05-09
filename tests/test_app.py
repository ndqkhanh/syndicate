from fastapi.testclient import TestClient
from syndicate.app import app

client = TestClient(app)


def test_healthz_and_agents():
    assert client.get("/healthz").json()["service"] == "syndicate"
    names = [a["name"] for a in client.get("/v1/agents").json()["agents"]]
    assert "research-agent" in names
    assert "writer-agent" in names


def test_workflow_happy_path():
    payload = {
        "task": "research + draft",
        "steps": [
            {"id": "s1", "agent": "research-agent", "operation": "research.survey",
             "input": {"topic": "harness engineering"}},
            {"id": "s2", "agent": "writer-agent", "operation": "writing.draft",
             "input": {"evidence": ["mock evidence 1"]}},
        ],
    }
    r = client.post("/v1/workflows", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert body["completed"] is True
    assert all(s["status"] == "completed" for s in body["steps"])


def test_unknown_agent_returns_404():
    r = client.post(
        "/v1/workflows",
        json={"task": "x", "steps": [
            {"id": "s1", "agent": "ghost", "operation": "x.y"}
        ]},
    )
    assert r.status_code == 404


def test_deny_rule_blocks_publish():
    r = client.post(
        "/v1/workflows",
        json={
            "task": "attempt publish",
            "steps": [{
                "id": "s1",
                "agent": "writer-agent",
                "operation": "publish.external",
            }],
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["completed"] is False
    assert body["denied_count"] == 1


def test_visibility_endpoint_returns_events():
    client.post(
        "/v1/workflows",
        json={"task": "x", "steps": [
            {"id": "s1", "agent": "research-agent", "operation": "research.survey"}
        ]},
    )
    r = client.get("/v1/visibility?limit=20")
    assert r.status_code == 200
    assert r.json()["count"] >= 2  # step.start + step.completed


def test_handoff_classes_endpoint():
    r = client.get("/v1/handoffs")
    assert r.status_code == 200
    assert "research-to-writing" in r.json()["classes"]
