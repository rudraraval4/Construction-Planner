"""Golden-number and invariant tests for the costing engine.

These lock the engine's output for a known input so accidental changes to
constants or formulas are caught. Built on in-memory model instances (no DB).
"""

import pytest

from app.core.engine import calculate
from app.models import Project, ProjectSpecs


def _project(**overrides) -> Project:
    base = {
        "id": 1,
        "name": "Test",
        "city": "Pune",
        "state": "Maharashtra",
        "floors": 2,
        "total_bua_sqft": 2000.0,
        "rate_overrides": "{}",
    }
    base.update(overrides)
    return Project(**base)


def _specs(**overrides) -> ProjectSpecs:
    base = {
        "concrete_grade": "M25",
        "steel_grade": "Fe500",
        "wall_material": "aac",
        "quality_tier": "standard",
    }
    base.update(overrides)
    return ProjectSpecs(**base)


def test_golden_total_for_known_aac_project():
    """Locks the full output for AAC, M25, 2 floors, 2000 sqft, Pune."""
    result = calculate(_project(), _specs())
    cs = result.cost_summary
    assert cs["total_cost"] == pytest.approx(4475061.8)
    assert cs["subtotal"] == pytest.approx(3060875.91)
    assert cs["cost_per_sqft"] == pytest.approx(2237.53)
    assert cs["rate_source"] == "city:Pune"
    assert len(result.boq) == 23


def test_cost_summary_is_internally_consistent():
    cs = calculate(_project(), _specs()).cost_summary
    assert cs["subtotal"] == pytest.approx(
        cs["material_cost"] + cs["labor_cost"] + cs["equipment_cost"], rel=1e-3
    )
    assert cs["overhead_amount"] == pytest.approx(
        cs["subtotal"] * cs["overhead_percent"] / 100, rel=1e-3
    )
    pre_tax = cs["subtotal"] + cs["overhead_amount"] + cs["contingency_amount"]
    assert cs["gst_amount"] == pytest.approx(pre_tax * cs["gst_percent"] / 100, rel=1e-3)
    assert cs["total_cost"] == pytest.approx(pre_tax + cs["gst_amount"], rel=1e-3)


def test_aac_uses_block_masonry_not_redbrick_fallback():
    result = calculate(_project(), _specs(wall_material="aac"))
    assert any("AAC" in row.description for row in result.boq)
    assert "aac" in result.materials
    assert not any("red-brick density" in n for n in result.cost_summary["defaults_applied"])


def test_freeform_aac_text_normalizes_to_aac():
    """'AAC block' (free-form) must resolve to the AAC path, not red brick."""
    result = calculate(_project(), _specs(wall_material="AAC block"))
    assert any("AAC" in row.description for row in result.boq)
    assert not any("red-brick density" in n for n in result.cost_summary["defaults_applied"])


def test_aac_is_cheaper_than_red_brick():
    aac = calculate(_project(), _specs(wall_material="aac")).cost_summary["total_cost"]
    brick = calculate(_project(), _specs(wall_material="red_brick")).cost_summary["total_cost"]
    assert aac < brick


def test_calculation_is_deterministic():
    a = calculate(_project(), _specs()).cost_summary["total_cost"]
    b = calculate(_project(), _specs()).cost_summary["total_cost"]
    assert a == b


def test_custom_quality_tier_uses_finishing_allowance():
    """Custom tier replaces itemized finishes with one ₹/sqft allowance line."""
    result = calculate(
        _project(),
        _specs(quality_tier="custom", custom_finishing_rate_per_sqft=900),
    )
    categories = {row.category for row in result.boq}
    # Itemized finish categories are gone, replaced by a single allowance.
    assert "Finishes" in categories
    assert {"Flooring", "Painting", "Joinery"} & categories == set()

    allowance = next(r for r in result.boq if r.category == "Finishes")
    assert allowance.rate == pytest.approx(900)
    # 2000 sqft BUA x 900 = 1,800,000
    assert allowance.amount == pytest.approx(2000 * 900, rel=1e-3)


def test_custom_mep_tiers_are_lump_sums():
    result = calculate(
        _project(),
        _specs(
            electrical_tier="custom",
            custom_electrical_lumpsum=300_000,
            plumbing_tier="custom",
            custom_plumbing_lumpsum=200_000,
        ),
    )
    elec = next(r for r in result.boq if r.category == "Electrical")
    plumb = next(r for r in result.boq if r.category == "Plumbing")
    for row, expected in ((elec, 300_000), (plumb, 200_000)):
        assert row.unit == "lump sum"
        assert row.quantity == pytest.approx(1)
        assert row.amount == pytest.approx(expected)


def test_custom_mep_tier_without_lumpsum_falls_back_to_standard():
    """A custom tier with no figure must not crash — it falls back and warns."""
    result = calculate(_project(), _specs(electrical_tier="custom"))
    elec = next(r for r in result.boq if r.category == "Electrical")
    assert elec.unit == "sqft"  # fell back to the per-sqft standard rate
    assert any("standard-tier rate applied" in n for n in result.cost_summary["defaults_applied"])


def test_custom_quality_tier_does_not_cascade_into_mep():
    """A custom quality tier must not make MEP tiers custom (they have no preset rate)."""
    result = calculate(
        _project(), _specs(quality_tier="custom", custom_finishing_rate_per_sqft=900)
    )
    elec = next(r for r in result.boq if r.category == "Electrical")
    assert elec.unit == "sqft"  # defaulted to standard, not custom
    assert elec.amount > 0


def test_higher_quality_tier_costs_more():
    basic = calculate(_project(), _specs(quality_tier="basic")).cost_summary["total_cost"]
    luxury = calculate(_project(), _specs(quality_tier="luxury")).cost_summary["total_cost"]
    assert luxury > basic


@pytest.mark.parametrize(
    "code",
    ["cement_opc_53_bag", "sand_river_cum", "steel_tmt_fe500_kg", "mason_skilled_day"],
)
def test_material_and_labor_overrides_change_total(code):
    """Regression: a rate override in Customize must move the headline total
    (the rate build-up feeds material AND labor rates into the BOQ)."""
    import json

    base = calculate(_project(), _specs()).cost_summary["total_cost"]
    p = _project(rate_overrides=json.dumps({code: 999_999.0}))
    bumped = calculate(p, _specs()).cost_summary["total_cost"]
    assert bumped > base


def test_custom_grade_cement_bags_drive_cost():
    """A custom concrete grade's cement-bags/cum must move the total (it feeds
    the RCC rate build-up, not just the material take-off)."""
    lean = calculate(
        _project(), _specs(concrete_grade="M40", custom_cement_bags_per_cum=5.0)
    ).cost_summary["total_cost"]
    rich = calculate(
        _project(), _specs(concrete_grade="M40", custom_cement_bags_per_cum=12.0)
    ).cost_summary["total_cost"]
    assert rich > lean


def test_absent_override_code_does_not_crash():
    """An override for a code the engine never uses is harmless."""
    import json

    p = _project(rate_overrides=json.dumps({"not_a_real_code": 123.0}))
    assert calculate(p, _specs()).cost_summary["total_cost"] > 0
