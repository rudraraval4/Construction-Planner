"""End-to-end API: calculate → report → schedule → compliance → PDF, plus ops."""

from fastapi.testclient import TestClient

PROJECT = {
    "name": "Villa",
    "city": "Pune",
    "state": "Maharashtra",
    "floors": 2,
    "total_bua_sqft": 2000,
    "specs": {"concrete_grade": "M25", "wall_material": "aac", "quality_tier": "standard"},
}


def _create(client, headers) -> int:
    resp = client.post("/projects", json=PROJECT, headers=headers)
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def test_calculate_returns_report(client: TestClient, auth_headers):
    pid = _create(client, auth_headers)
    resp = client.post(f"/projects/{pid}/calculate", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["cost_summary"]["total_cost"] > 0
    assert len(body["boq"]) > 0
    assert len(body["materials"]) > 0


def test_report_requires_prior_calculation(client: TestClient, auth_headers):
    pid = _create(client, auth_headers)
    assert client.get(f"/projects/{pid}/report", headers=auth_headers).status_code == 404
    client.post(f"/projects/{pid}/calculate", headers=auth_headers)
    assert client.get(f"/projects/{pid}/report", headers=auth_headers).status_code == 200


def test_schedule_and_compliance_generated_on_calculate(client: TestClient, auth_headers):
    pid = _create(client, auth_headers)
    client.post(f"/projects/{pid}/calculate", headers=auth_headers)
    schedule = client.get(f"/projects/{pid}/schedule", headers=auth_headers)
    compliance = client.get(f"/projects/{pid}/compliance", headers=auth_headers)
    assert schedule.status_code == 200 and len(schedule.json()) > 0
    assert compliance.status_code == 200 and len(compliance.json()) > 0


def test_pdf_download(client: TestClient, auth_headers):
    pid = _create(client, auth_headers)
    client.post(f"/projects/{pid}/calculate", headers=auth_headers)
    resp = client.get(f"/projects/{pid}/report/pdf", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content[:4] == b"%PDF"


def test_cannot_calculate_others_project(client: TestClient, auth_headers):
    from tests.conftest import register_user

    pid = _create(client, auth_headers)
    other = register_user(client, email="other@test.com")
    assert client.post(f"/projects/{pid}/calculate", headers=other).status_code == 404


def test_health_and_ready(client: TestClient):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/ready").json() == {"status": "ready"}
