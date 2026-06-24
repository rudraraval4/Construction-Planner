"""Project CRUD, cross-user isolation, and pagination."""

from fastapi.testclient import TestClient

from tests.conftest import register_user

NEW_PROJECT = {
    "name": "Villa",
    "city": "Pune",
    "state": "Maharashtra",
    "floors": 2,
    "total_bua_sqft": 2000,
    "specs": {"concrete_grade": "M25", "wall_material": "aac", "quality_tier": "standard"},
}


def _create(client, headers, **overrides) -> int:
    payload = {**NEW_PROJECT, **overrides}
    resp = client.post("/projects", json=payload, headers=headers)
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def test_create_and_get_project(client: TestClient, auth_headers):
    pid = _create(client, auth_headers)
    resp = client.get(f"/projects/{pid}", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == "Villa"
    assert body["specs"]["wall_material"] == "aac"


def test_update_project(client: TestClient, auth_headers):
    pid = _create(client, auth_headers)
    resp = client.put(f"/projects/{pid}", json={"name": "Renamed"}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == "Renamed"


def test_delete_project(client: TestClient, auth_headers):
    pid = _create(client, auth_headers)
    assert client.delete(f"/projects/{pid}", headers=auth_headers).status_code == 204
    assert client.get(f"/projects/{pid}", headers=auth_headers).status_code == 404


def test_user_cannot_access_another_users_project(client: TestClient):
    # User A creates a project.
    a_headers = register_user(client, email="a@test.com")
    pid = _create(client, a_headers)

    # User B must not see, update, or delete it.
    b_headers = register_user(client, email="b@test.com")
    assert client.get(f"/projects/{pid}", headers=b_headers).status_code == 404
    assert (
        client.put(f"/projects/{pid}", json={"name": "Hijack"}, headers=b_headers).status_code
        == 404
    )
    assert client.delete(f"/projects/{pid}", headers=b_headers).status_code == 404


def test_list_only_returns_own_projects(client: TestClient):
    a_headers = register_user(client, email="a@test.com")
    _create(client, a_headers)
    _create(client, a_headers)

    b_headers = register_user(client, email="b@test.com")
    _create(client, b_headers)

    a_list = client.get("/projects", headers=a_headers).json()
    b_list = client.get("/projects", headers=b_headers).json()
    assert len(a_list) == 2
    assert len(b_list) == 1


def test_pagination_limits_results(client: TestClient, auth_headers):
    for _ in range(3):
        _create(client, auth_headers)
    page = client.get("/projects?limit=2&offset=0", headers=auth_headers).json()
    assert len(page) == 2


def test_pagination_rejects_invalid_limit(client: TestClient, auth_headers):
    assert client.get("/projects?limit=0", headers=auth_headers).status_code == 422
    assert client.get("/projects?limit=999", headers=auth_headers).status_code == 422


def test_stats_aggregate(client: TestClient, auth_headers):
    # Two projects, one calculated.
    pid = _create(client, auth_headers)
    _create(client, auth_headers)
    client.post(f"/projects/{pid}/calculate", headers=auth_headers)

    stats = client.get("/projects/stats", headers=auth_headers).json()
    assert stats["total_projects"] == 2
    assert stats["calculated_count"] == 1
    assert stats["draft_count"] == 1
    assert stats["total_bua_sqft"] == 4000.0  # 2 x 2000
    assert stats["total_cost"] > 0
    assert stats["avg_cost_per_sqft"] > 0
