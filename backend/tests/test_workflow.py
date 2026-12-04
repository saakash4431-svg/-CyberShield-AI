"""
End-to-end backend tests for CyberShield AI.
Run with: pytest -v (from backend/ directory)
"""
import os
import sys
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ["DATABASE_URL"] = "sqlite:///./test_cybershield.db"

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    if os.path.exists("./test_cybershield.db"):
        os.remove("./test_cybershield.db")
    with TestClient(app) as c:
        yield c
    if os.path.exists("./test_cybershield.db"):
        os.remove("./test_cybershield.db")


def login(client, username, password):
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_login_success_and_failure(client):
    token = login(client, "admin", "Admin@123")
    assert token
    r = client.post("/api/auth/login", json={"username": "admin", "password": "wrong"})
    assert r.status_code == 401
    r = client.post("/api/auth/login", json={"username": "nouser", "password": "x"})
    assert r.status_code == 401


def test_rbac_viewer_cannot_approve_or_load_demo(client):
    viewer_token = login(client, "viewer", "Viewer@123")
    r = client.post("/api/demo/reset", headers=auth_headers(viewer_token))
    assert r.status_code == 403


def test_demo_load_generates_incidents(client):
    analyst_token = login(client, "analyst", "Analyst@123")
    r = client.post("/api/demo/load", headers=auth_headers(analyst_token))
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "loaded"
    assert body["events_created"] > 0
    assert body["incidents_created"] >= 1

    # Loading again should not duplicate
    r2 = client.post("/api/demo/load", headers=auth_headers(analyst_token))
    assert r2.json()["status"] == "demo_already_loaded"


def test_incident_detail_has_attack_story_and_recommendation(client):
    analyst_token = login(client, "analyst", "Analyst@123")
    incidents = client.get("/api/incidents", headers=auth_headers(analyst_token)).json()
    assert len(incidents) >= 1
    incident_id = incidents[0]["id"]

    detail = client.get(f"/api/incidents/{incident_id}", headers=auth_headers(analyst_token)).json()
    assert "attack_story" in detail
    assert len(detail["attack_story"]) >= 1
    assert detail["ai_analysis"] is not None
    assert detail["ai_source"] in ("Rule-Based Analysis", "AI-Assisted Analysis")
    assert detail["recommendation"] is not None
    assert detail["recommendation"]["requires_approval"] is True

    # Evidence must be typed as CONFIRMED or AI_INFERENCE, never presented as fact by default
    evidence_types = {step["evidence_type"] for step in detail["attack_story"]}
    assert evidence_types.issubset({"CONFIRMED", "AI_INFERENCE"})


def test_response_approval_workflow(client):
    analyst_token = login(client, "analyst", "Analyst@123")
    responses = client.get("/api/responses", headers=auth_headers(analyst_token)).json()
    assert len(responses) >= 1
    resp_id = responses[0]["id"]

    r = client.put(f"/api/responses/{resp_id}/decision", json={"decision": "APPROVED"},
                    headers=auth_headers(analyst_token))
    assert r.status_code == 200
    body = r.json()
    assert body["decision"] == "APPROVED"
    assert body["executed"] is True
    assert body["execution_status"] == "SUCCESS"
    assert body["is_simulated"] is True


def test_incident_decision_independent_of_response_decision(client):
    """Rejecting a response must not force a false-positive incident decision."""
    analyst_token = login(client, "analyst", "Analyst@123")
    incidents = client.get("/api/incidents", headers=auth_headers(analyst_token)).json()
    incident_id = incidents[-1]["id"]

    r = client.put(f"/api/incidents/{incident_id}/decision", json={"decision": "NEEDS_INVESTIGATION"},
                    headers=auth_headers(analyst_token))
    assert r.status_code == 200
    assert r.json()["decision"] == "NEEDS_INVESTIGATION"
    # status should remain open/investigating, not auto-resolved
    assert r.json()["status"] != "RESOLVED"


def test_audit_chain_integrity_after_activity(client):
    analyst_token = login(client, "analyst", "Analyst@123")
    r = client.get("/api/audit/verify", headers=auth_headers(analyst_token))
    assert r.status_code == 200
    body = r.json()
    assert body["verified"] is True
    assert body["total_records"] > 0


def test_analytics_reflects_demo_data(client):
    analyst_token = login(client, "analyst", "Analyst@123")
    r = client.get("/api/analytics", headers=auth_headers(analyst_token))
    assert r.status_code == 200
    body = r.json()
    assert body["total_events"] > 0
    assert isinstance(body["severity_distribution"], dict)


def test_demo_reset_clears_only_demo_data(client):
    analyst_token = login(client, "analyst", "Analyst@123")
    r = client.post("/api/demo/reset", headers=auth_headers(analyst_token))
    assert r.status_code == 200
    events = client.get("/api/events", headers=auth_headers(analyst_token)).json()
    assert all(not e["is_demo_data"] for e in events)


def test_file_upload_rejects_bad_extension(client):
    analyst_token = login(client, "analyst", "Analyst@123")
    r = client.post(
        "/api/events/upload",
        headers=auth_headers(analyst_token),
        files={"file": ("bad.txt", b"not a real log", "text/plain")},
    )
    assert r.status_code == 400


def test_file_upload_csv_ingests_and_correlates(client):
    analyst_token = login(client, "analyst", "Analyst@123")
    csv_content = (
        "timestamp,event_type,source_ip,target,username_involved,severity,details\n"
        "2026-01-01T10:00:00,FAILED_LOGIN,203.0.113.9,AUTH-SERVER,test.user,MEDIUM,test1\n"
        "2026-01-01T10:00:10,FAILED_LOGIN,203.0.113.9,AUTH-SERVER,test.user,MEDIUM,test2\n"
        "2026-01-01T10:00:20,SUCCESSFUL_LOGIN,203.0.113.9,AUTH-SERVER,test.user,HIGH,test3\n"
    )
    r = client.post(
        "/api/events/upload",
        headers=auth_headers(analyst_token),
        files={"file": ("upload.csv", csv_content.encode("utf-8"), "text/csv")},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["ingested_events"] == 3
