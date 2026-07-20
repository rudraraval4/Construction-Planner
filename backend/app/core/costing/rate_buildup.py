"""Rate build-up (analysis of rates) for grey-structure BOQ lines.

Each builder returns a :class:`RateParts` (material / labor / equipment split and
total) for one unit of finished work, computed from the resolved material and
labor rates plus productivity coefficients in ``app.core.constants``. Because the
rates come from the :class:`~app.core.costing.rates.RateResolver`, per-project
overrides and city-specific rates flow into the total automatically — so raising
the cement or mason rate in Customize now changes the headline estimate.

Finishes (flooring/paint/joinery) and MEP are intentionally NOT built up here:
they have no modeled material take-off and keep their per-unit composite rates.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.core import constants as C
from app.core.costing.rates import RateResolver


@dataclass(frozen=True)
class RateParts:
    """Per-unit rate split into cost-stack buckets (INR)."""

    material: float = 0.0
    labor: float = 0.0
    equipment: float = 0.0

    @property
    def total(self) -> float:
        return self.material + self.labor + self.equipment


def _mat(rates: RateResolver, code: str) -> float:
    """Resolved material rate, falling back to a seed default if absent."""
    return rates.get(code) or C.MATERIAL_RATE_FALLBACK.get(code, 0.0)


def _lab(rates: RateResolver, role: str) -> float:
    """Resolved labor day-rate for a role (mason/helper/…)."""
    code = C.LABOR_RATE_CODE[role]
    return rates.get(code) or C.LABOR_RATE_FALLBACK.get(code, 0.0)


def _labor_cost(rates: RateResolver, coeff_key: str) -> float:
    """Sum (man-days × day-rate) for every role in a LABOR_COEFF entry."""
    return sum(days * _lab(rates, role) for role, days in C.LABOR_COEFF[coeff_key].items())


def excavation_rate(rates: RateResolver) -> RateParts:
    """Excavation in ordinary soil, per cum. Machine-led with hand trimming."""
    labor = _labor_cost(rates, "excavation_per_cum")
    return RateParts(labor=labor, equipment=C.EXCAVATION_MACHINE_PER_CUM)


def _concrete_rate(rates: RateResolver, mix: dict, coeff_key: str, *, formwork: bool) -> RateParts:
    material = (
        mix["cement_bags"] * _mat(rates, "cement_opc_53_bag")
        + mix["sand_cum"] * _mat(rates, "sand_river_cum")
        + mix["agg_cum"] * _mat(rates, "aggregate_20mm_cum")
    )
    labor = _labor_cost(rates, coeff_key)
    if formwork:
        labor += _labor_cost(rates, "formwork_per_cum_rcc")
        material += C.FORMWORK_PLY_PER_CUM_RCC
    material += material * C.SUNDRY_PCT / 100
    return RateParts(material=round(material, 2), labor=round(labor, 2))


def pcc_rate(rates: RateResolver) -> RateParts:
    """Plain cement concrete (M10), per cum — no formwork."""
    return _concrete_rate(rates, C.CONCRETE_MIX["M10"], "pcc_per_cum", formwork=False)


def rcc_rate(
    rates: RateResolver, grade: str, custom_cement_bags_per_cum: float | None = None
) -> RateParts:
    """Reinforced cement concrete, per cum — site-mix + formwork. Excludes steel
    (a separate BOQ line) so material overrides don't double-count. For a custom
    grade, an engineer-supplied cement-bags/cum scales the mix (and hence cost)."""
    mix = C.concrete_mix(grade, custom_cement_bags_per_cum)
    return _concrete_rate(rates, mix, "rcc_concreting_per_cum", formwork=True)


def steel_rate(rates: RateResolver) -> RateParts:
    """TMT reinforcement, per kg — steel + bar-bending labor + binding wire."""
    material = _mat(rates, "steel_tmt_fe500_kg")
    material += material * C.BINDING_WIRE_PCT / 100
    labor = _labor_cost(rates, "steel_per_kg")
    return RateParts(material=round(material, 2), labor=round(labor, 2))


def masonry_rate(rates: RateResolver, wall_material: str) -> RateParts:
    """Masonry, per cum of wall — blocks/bricks + mortar + labor."""
    if wall_material == "aac":
        material = _mat(rates, "brick_aac_cum") + C.AAC_ADHESIVE_PER_CUM
        labor = _labor_cost(rates, "aac_masonry_per_cum")
        material += material * C.SUNDRY_PCT / 100
        return RateParts(material=round(material, 2), labor=round(labor, 2))

    # Brick / fly-ash / custom: bricks priced per 1000, plus CM 1:6 mortar.
    brick_code = "brick_fly_ash_per_1000" if wall_material == "fly_ash" else "brick_red_per_1000"
    bricks = C.BRICKS_PER_CUM / 1000 * _mat(rates, brick_code)
    mortar_cum = C.MORTAR_PER_BRICKWORK_CUM
    mortar = (
        mortar_cum * C.MORTAR_MIX["1:6"]["cement_bags"] * _mat(rates, "cement_opc_53_bag")
        + mortar_cum * C.MORTAR_MIX["1:6"]["sand_cum"] * _mat(rates, "sand_river_cum")
    )
    material = bricks + mortar
    material += material * C.SUNDRY_PCT / 100
    labor = _labor_cost(rates, "brick_masonry_per_cum")
    return RateParts(material=round(material, 2), labor=round(labor, 2))


# Plaster kind → (thickness key, mortar mix ratio, labor coeff key)
_PLASTER = {
    "internal": ("internal", "1:4", "plaster_internal_per_sqm"),
    "external": ("external", "1:4", "plaster_external_per_sqm"),
    "ceiling": ("ceiling", "1:3", "plaster_ceiling_per_sqm"),
}


def plaster_rate(rates: RateResolver, kind: str) -> RateParts:
    """Cement plaster, per sqm — mortar (cement + sand) + labor."""
    thick_key, mix_ratio, coeff_key = _PLASTER[kind]
    dry_cum = C.PLASTER_THICKNESS_M[thick_key] * C.MORTAR_DRY_VOLUME_FACTOR
    mix = C.MORTAR_MIX[mix_ratio]
    material = (
        dry_cum * mix["cement_bags"] * _mat(rates, "cement_opc_53_bag")
        + dry_cum * mix["sand_cum"] * _mat(rates, "sand_river_cum")
    )
    material += material * C.SUNDRY_PCT / 100
    labor = _labor_cost(rates, coeff_key)
    return RateParts(material=round(material, 2), labor=round(labor, 2))
