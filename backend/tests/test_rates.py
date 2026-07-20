"""Rate resolution priority: user override → city → pan-India fallback."""

from fastapi.testclient import TestClient

from app.core.costing.rates import RateResolver, covered_cities

# Known seed values (app/data/rates_seed.json):
#   cement_opc_53_bag: pan-India 400, Pune 415
#   steel_tmt_fe500_kg: pan-India 68, not overridden in Pune
PAN_CEMENT = 400.0
PUNE_CEMENT = 415.0
PAN_STEEL = 68.0


def test_city_rate_overrides_pan_india():
    r = RateResolver(city="Pune", state="Maharashtra")
    assert r.get("cement_opc_53_bag") == PUNE_CEMENT


def test_falls_back_to_pan_india_when_city_lacks_code():
    r = RateResolver(city="Pune", state="Maharashtra")
    assert r.get("steel_tmt_fe500_kg") == PAN_STEEL


def test_unknown_city_uses_pan_india():
    r = RateResolver(city="Nowhere", state="Nowhere")
    assert r.get("cement_opc_53_bag") == PAN_CEMENT


def test_user_override_wins_over_city():
    r = RateResolver(city="Pune", state="Maharashtra", overrides={"cement_opc_53_bag": 999.0})
    assert r.get("cement_opc_53_bag") == 999.0
    assert "cement_opc_53_bag" in r.used_overrides


def test_unknown_code_returns_none():
    r = RateResolver(city="Pune")
    assert r.get("does_not_exist") is None


def test_must_raises_for_unknown_code():
    r = RateResolver(city="Pune")
    try:
        r.must("does_not_exist")
    except KeyError:
        pass
    else:  # pragma: no cover
        raise AssertionError("must() should raise KeyError for an unknown code")


def test_describe_reflects_source():
    assert "city:Pune" in RateResolver(city="Pune").describe()
    assert "pan-india" in RateResolver(city="Nowhere", state="X").describe()


def test_city_match_is_case_insensitive():
    assert RateResolver(city="ahmedabad").describe() == RateResolver(city="Ahmedabad").describe()


def test_baroda_alias_resolves_to_vadodara():
    assert "city:Vadodara" in RateResolver(city="Baroda").describe()


def test_covered_cities_includes_gujarat():
    cities = covered_cities()
    for c in ("Ahmedabad", "Vadodara", "Bhavnagar"):
        assert c in cities


def test_city_preview_covered(client: TestClient, auth_headers):
    resp = client.get("/rates/city-preview", params={"city": "Ahmedabad"}, headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["covered"] is True
    assert body["matched_city"] == "Ahmedabad"
    assert len(body["rates"]) > 0
    cement = next(r for r in body["rates"] if r["code"] == "cement_opc_53_bag")
    assert cement["city_rate"] == 395 and cement["default_rate"] == 400


def test_city_preview_uncovered_lists_alternatives(client: TestClient, auth_headers):
    resp = client.get("/rates/city-preview", params={"city": "Jaipur"}, headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["covered"] is False
    assert body["rates"] == []
    assert "Ahmedabad" in body["covered_cities"]


def test_city_preview_requires_auth(client: TestClient):
    assert client.get("/rates/city-preview", params={"city": "Ahmedabad"}).status_code == 401
