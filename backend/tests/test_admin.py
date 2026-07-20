"""Admin rate management: authorization gate, CRUD, and live recalculation."""

from fastapi.testclient import TestClient

PROJECT = {
    "name": "Villa",
    "city": "Pune",
    "state": "Maharashtra",
    "floors": 2,
    "total_bua_sqft": 2000,
    "specs": {"concrete_grade": "M25", "wall_material": "aac", "quality_tier": "standard"},
}


def test_seed_populated_rates(admin_headers, client: TestClient):
    rates = client.get("/admin/rates", headers=admin_headers).json()
    # 46 pan-India defaults plus per-city overrides; grows as cities are added.
    assert len(rates) >= 100
    assert any(r["scope"] == "pan" for r in rates)
    assert any(r["scope"] == "city" for r in rates)


def test_non_admin_is_forbidden(client: TestClient, auth_headers):
    resp = client.get("/admin/rates", headers=auth_headers)
    assert resp.status_code == 403
    assert resp.json()["code"] == "forbidden"


def test_unauthenticated_is_rejected(client: TestClient):
    assert client.get("/admin/rates").status_code == 401


def _find_rate(client, headers, code: str, scope: str = "pan") -> dict:
    rates = client.get(f"/admin/rates?scope={scope}", headers=headers).json()
    return next(r for r in rates if r["code"] == code)


def test_admin_edit_changes_recalculation(client: TestClient, admin_headers):
    # Baseline calculation.
    pid = client.post("/projects", json=PROJECT, headers=admin_headers).json()["id"]
    before = client.post(f"/projects/{pid}/calculate", headers=admin_headers).json()
    base_total = before["cost_summary"]["total_cost"]

    # Triple the pan-India steel rate (Pune has no steel override → falls back to pan).
    steel = _find_rate(client, admin_headers, "steel_tmt_fe500_kg")
    patched = client.patch(
        f"/admin/rates/{steel['id']}",
        json={"value": steel["value"] * 3},
        headers=admin_headers,
    )
    assert patched.status_code == 200

    # Recalculation must reflect the new rate (cache invalidated on edit).
    after = client.post(f"/projects/{pid}/calculate", headers=admin_headers).json()
    assert after["cost_summary"]["total_cost"] > base_total


def test_create_and_delete_rate(client: TestClient, admin_headers):
    created = client.post(
        "/admin/rates",
        json={
            "scope": "city",
            "scope_key": "Surat",
            "bucket": "materials",
            "code": "cement_opc_53_bag",
            "value": 420,
            "unit": "bag",
        },
        headers=admin_headers,
    )
    assert created.status_code == 201
    rate_id = created.json()["id"]

    # Duplicate create conflicts.
    dup = client.post(
        "/admin/rates",
        json={
            "scope": "city",
            "scope_key": "Surat",
            "bucket": "materials",
            "code": "cement_opc_53_bag",
            "value": 999,
        },
        headers=admin_headers,
    )
    assert dup.status_code == 409

    assert client.delete(f"/admin/rates/{rate_id}", headers=admin_headers).status_code == 204


def test_update_missing_rate_404(client: TestClient, admin_headers):
    assert (
        client.patch("/admin/rates/999999", json={"value": 1}, headers=admin_headers).status_code
        == 404
    )
