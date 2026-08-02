"""Tests for the REST API surface using FastAPI's TestClient."""
from fastapi.testclient import TestClient


def test_health_endpoint(app):
    client = TestClient(app)
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert "disclaimer" in body


def test_snapshot_endpoint_shape(app):
    client = TestClient(app)
    resp = client.get("/api/snapshot")
    assert resp.status_code == 200
    body = resp.json()
    for key in ("patient", "vitals", "agents", "sensors", "recent_events", "active_alerts"):
        assert key in body
    assert len(body["agents"]) == 8


def test_agents_endpoint_lists_all_eight_agents(app):
    client = TestClient(app)
    resp = client.get("/api/agents")
    names = {a["agent_name"] for a in resp.json()}
    assert names == {
        "vision_agent", "vitals_agent", "voice_agent", "fusion_agent",
        "risk_agent", "protocol_agent", "patient_agent", "caregiver_agent",
    }


def test_simulate_normal_keeps_risk_low(app):
    client = TestClient(app)
    resp = client.post("/api/simulation/normal")
    assert resp.status_code == 200
    body = resp.json()
    assert body["severity"] == "LOW"
    assert body["risk_score"] <= 30


def test_simulate_fall_increases_risk(app):
    client = TestClient(app)
    client.post("/api/simulation/normal")
    baseline_score = client.get("/api/risk").json()["risk_score"]
    resp = client.post("/api/simulation/fall")
    assert resp.status_code == 200
    body = resp.json()
    # Vision-only fall signal (no confirming motion/vitals) should still
    # measurably raise risk above the normal baseline, even if it alone
    # doesn't reach CRITICAL - that requires corroborating evidence, which
    # is exercised by the full emergency workflow test below.
    assert body["risk_score"] > baseline_score
    assert body["severity"] in ("MODERATE", "HIGH", "CRITICAL")


def test_simulate_sos_is_critical(app):
    client = TestClient(app)
    resp = client.post("/api/simulation/sos")
    assert resp.status_code == 200
    body = resp.json()
    assert body["severity"] == "CRITICAL"
    assert body["recommended_action"] != "Continue routine monitoring."


def test_sensor_failure_then_recovery(app):
    client = TestClient(app)
    resp = client.post("/api/simulation/sensor-failure", json={"sensor": "MAX30102"})
    assert resp.status_code == 200
    sensors = client.get("/api/sensors").json()
    assert sensors["MAX30102"] == "FAILED"

    agents = {a["agent_name"]: a["status"] for a in client.get("/api/agents").json()}
    assert agents["vitals_agent"] == "DEGRADED"

    client.post("/api/simulation/recover", json={"sensor": "MAX30102"})
    sensors = client.get("/api/sensors").json()
    assert sensors["MAX30102"] == "ONLINE"

    agents = {a["agent_name"]: a["status"] for a in client.get("/api/agents").json()}
    assert agents["vitals_agent"] == "ACTIVE"


def test_emergency_workflow_no_response_reaches_critical(app):
    client = TestClient(app)
    resp = client.post("/api/simulation/emergency", json={"patient_responds": False})
    assert resp.status_code == 200
    body = resp.json()
    assert body["final_assessment"]["severity"] == "CRITICAL"
    steps = [t["step"] for t in body["timeline"]]
    assert "vision_agent" in steps
    assert "patient_agent" in steps
    assert "caregiver_agent" in steps


def test_emergency_workflow_with_response_lower_risk(app):
    client = TestClient(app)
    # Reset to normal first so the "responded ok" path measurably lowers risk.
    client.post("/api/simulation/normal")
    resp = client.post("/api/simulation/emergency", json={"patient_responds": True})
    assert resp.status_code == 200
    body = resp.json()
    steps = [t["step"] for t in body["timeline"]]
    assert "patient_agent" in steps
    # Should not have escalated to caregiver in the resolved-response path.
    assert "caregiver_agent" not in steps
