"""Rate resolution priority: user override → city → pan-India fallback."""

from app.core.costing.rates import RateResolver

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
