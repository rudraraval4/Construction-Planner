from fastapi.testclient import TestClient

PROJECT = {
    "name": "Custom Villa",
    "city": "Pune",
    "state": "Maharashtra",
    "floors": 2,
    "total_bua_sqft": 2000,
    "specs": {
        "concrete_grade": "M25",
        "wall_material": "aac",
        "quality_tier": "custom",
        "custom_finishing_rate_per_sqft": 900,
        "electrical_tier": "custom",
        "custom_electrical_lumpsum": 300000,
        "plumbing_tier": "custom",
        "custom_plumbing_lumpsum": 200000,
    },
}


def test_custom_tiers_roundtrip_through_api(client: TestClient, auth_headers):
    created = client.post("/projects", json=PROJECT, headers=auth_headers)
    assert created.status_code == 201, created.text
    pid = created.json()["id"]
    # specs persisted
    specs = client.get(f"/projects/{pid}", headers=auth_headers).json()["specs"]
    assert specs["quality_tier"] == "custom"
    assert specs["custom_finishing_rate_per_sqft"] == 900
    assert specs["custom_electrical_lumpsum"] == 300000

    report = client.post(f"/projects/{pid}/calculate", headers=auth_headers).json()
    cats = {r["category"] for r in report["boq"]}
    assert "Finishes" in cats and not ({"Flooring", "Painting", "Joinery"} & cats)
    elec = next(r for r in report["boq"] if r["category"] == "Electrical")
    assert elec["unit"] == "lump sum" and elec["amount"] == 300000
