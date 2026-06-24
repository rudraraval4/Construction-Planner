"""Metrics endpoint and request instrumentation."""

from fastapi.testclient import TestClient


def test_metrics_endpoint_exposes_prometheus(client: TestClient):
    # Generate a request so a metric exists.
    client.get("/health")
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert "text/plain" in resp.headers["content-type"]
    assert "http_requests_total" in resp.text


def test_metrics_use_route_template_not_raw_path(client: TestClient, auth_headers):
    # Two different project IDs must collapse to one /projects/{project_id} label.
    pid = client.post("/projects", json={"name": "A"}, headers=auth_headers).json()["id"]
    client.get(f"/projects/{pid}", headers=auth_headers)
    body = client.get("/metrics").text
    assert "/projects/{project_id}" in body
