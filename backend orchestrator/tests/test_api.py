"""API tests for the AI Disruption Recovery & Asset Response Orchestrator backend."""

from fastapi.testclient import TestClient

from app.main import app, store


client = TestClient(app)


def setup_function() -> None:
    store.reset()


def test_health_and_initial_incident() -> None:
    health_res = client.get("/health")
    assert health_res.status_code == 200
    assert health_res.json()["status"] == "ok"
    assert len(health_res.json()["agents"]) == 4

    res = client.get("/api/incident")
    assert res.status_code == 200
    data = res.json()
    assert data["title"] == "Runway 27R Closure"
    assert data["recommendedPlanId"] == "plan-a"
    assert data["selectedPlanId"] == "plan-a"
    assert data["metrics"]["flights"] == 14
    assert data["metrics"]["travelers"] == 1420
    assert data["assetTriage"]["status"] == "En Route"
    assert len(data["plans"]) == 3


def test_escalate_and_reset_flow() -> None:
    res = client.post("/api/incident/escalate", json={"extraMinutes": 35, "reason": "Storm Extended"})
    assert res.status_code == 200
    data = res.json()
    assert data["stormExtended"] is True
    assert data["recommendedPlanId"] == "plan-c"
    assert data["selectedPlanId"] == "plan-c"
    assert data["metrics"]["flights"] == 21
    assert data["metrics"]["travelers"] == 2190
    assert data["metrics"]["crewRisk"] == 7
    assert data["metrics"]["cost"] == "$276k"
    assert data["assetTriage"]["status"] == "Lightning Hold"
    assert data["assetTriage"]["eta"] == "34 min"

    plan_a = next(p for p in data["plans"] if p["id"] == "plan-a")
    assert plan_a["delay"] == "65m"
    assert plan_a["crewRisk"] == "2 Crews"
    assert plan_a["cost"] == "$164k"

    reset_res = client.post("/api/incident/reset")
    assert reset_res.status_code == 200
    reset_data = reset_res.json()
    assert reset_data["stormExtended"] is False
    assert reset_data["recommendedPlanId"] == "plan-a"
    assert reset_data["metrics"]["flights"] == 14


def test_decision_approve_and_override() -> None:
    approve_res = client.post(
        "/api/incident/decision",
        json={"planId": "plan-a", "note": ""},
    )
    assert approve_res.status_code == 200
    assert approve_res.json()["decision"]["type"] == "Approved"
    assert approve_res.json()["decision"]["code"] == "Plan A"

    override_res = client.post(
        "/api/incident/decision",
        json={"planId": "plan-b", "note": "Keep passengers at Hub-A"},
    )
    assert override_res.status_code == 200
    body = override_res.json()
    assert body["decision"]["type"] == "Overridden"
    assert body["decision"]["code"] == "Plan B"
    assert body["log"][0] == "Overridden: Plan B (Keep passengers at Hub-A)"


def test_notify_travelers() -> None:
    client.post("/api/incident/select-plan", json={"planId": "plan-b"})
    notify_res = client.post("/api/incident/notify", json={"planId": "plan-b"})
    assert notify_res.status_code == 200
    data = notify_res.json()
    assert data["alertSent"] is True
    assert data["log"][0] == "Sent Plan B alert to 1,420 travelers"
    comms_agent = next(a for a in data["agents"] if a["id"] == "comms")
    assert comms_agent["state"] == "Sent (1,420)"


def test_ingest_custom_disruption() -> None:
    res = client.post(
        "/api/incident/disruptions",
        json={
            "title": "North Corridor Signal Failure",
            "hub": "RAIL-NE",
            "cause": "Track Circuit Fault",
            "asset": "Signal Box #12",
            "crew": "Signal Crew Alpha",
            "impactedServices": 9,
            "affectedTravelers": 3200,
            "severity": "HIGH",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["title"] == "North Corridor Signal Failure"
    assert data["severity"] == "HIGH"
    assert data["metrics"]["flights"] == 9
    assert data["metrics"]["travelers"] == 3200
    assert data["assetTriage"]["asset"] == "Signal Box #12"
    assert data["assetTriage"]["crew"] == "Signal Crew Alpha"


def test_unknown_plan_returns_404() -> None:
    res = client.post("/api/incident/select-plan", json={"planId": "plan-z"})
    assert res.status_code == 404
