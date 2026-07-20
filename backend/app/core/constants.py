"""Engineering constants used by the calculation engine.

Sources: IS 456:2000, IS 1200, CPWD DSR. See docs/calculations.md.
All quantities in SI internally (m, cum, sqm, kg) unless noted.
"""

SQFT_PER_SQM = 10.7639
CUM_PER_CFT = 0.0283168

# Cement bags (50 kg) and sand+aggregate (cum) per cum of CONCRETE
CONCRETE_MIX = {
    "M10": {"cement_bags": 4.4, "sand_cum": 0.46, "agg_cum": 0.92},
    "M15": {"cement_bags": 6.4, "sand_cum": 0.42, "agg_cum": 0.84},
    "M20": {"cement_bags": 7.87, "sand_cum": 0.41, "agg_cum": 0.82},
    "M25": {"cement_bags": 8.65, "sand_cum": 0.40, "agg_cum": 0.80},
    "M30": {"cement_bags": 9.50, "sand_cum": 0.39, "agg_cum": 0.78},
}

def concrete_mix(grade: str, custom_cement_bags_per_cum: float | None = None) -> dict:
    """Effective mix (cement bags + sand + aggregate per cum) for a grade.

    Known grades use their `CONCRETE_MIX` row. For a genuinely custom grade
    (e.g. M40) with an engineer-supplied cement-bags figure, scale the M20
    baseline so sand/aggregate stay coherent (more cement → proportionally less
    sand). Shared by the material take-off and the RCC rate build-up so both
    reflect the same mix.
    """
    base = CONCRETE_MIX.get(grade) or CONCRETE_MIX["M20"]
    if custom_cement_bags_per_cum and grade not in CONCRETE_MIX:
        scale = custom_cement_bags_per_cum / base["cement_bags"]
        return {
            "cement_bags": custom_cement_bags_per_cum,
            "sand_cum": base["sand_cum"] / max(scale, 0.5),
            "agg_cum": base["agg_cum"],
        }
    return base


# Cement bags (50 kg) + sand (cum) per cum of MORTAR
MORTAR_MIX = {
    "1:3": {"cement_bags": 8.6, "sand_cum": 1.0},  # ceiling plaster
    "1:4": {"cement_bags": 6.0, "sand_cum": 1.0},  # plaster
    "1:6": {"cement_bags": 4.4, "sand_cum": 1.0},  # brickwork
}

# Steel reinforcement (kg) per cum of CONCRETE — IS 456 thumb rules
STEEL_KG_PER_CUM = {
    "footing": 75,
    "column": 200,
    "beam": 150,
    "slab": 90,
    "staircase": 120,
    "lintel": 130,
}

# Brick / block
BRICKS_PER_CUM = 500  # 230x115x75 + 10mm mortar
# AAC block 600x200x200 (≈0.024 cum/block) + thin-bed joint → ~41 blocks/cum.
# AAC is costed per cum (see engine), so this is reference/fallback only.
AAC_BLOCKS_PER_CUM = 41
MORTAR_PER_BRICKWORK_CUM = 0.30  # cum mortar per cum of brickwork
# AAC uses thin-bed adhesive, not CM 1:6 — far less mortar per cum of masonry.
MORTAR_PER_AAC_CUM = 0.05

# Plaster
PLASTER_THICKNESS_M = {
    "internal": 0.012,
    "external": 0.020,
    "ceiling": 0.006,
}
MORTAR_DRY_VOLUME_FACTOR = 1.33  # wet→dry

# RCC structure defaults (when user doesn't supply)
DEFAULT_COLUMN_W_M = 0.23
DEFAULT_COLUMN_D_M = 0.45
DEFAULT_BEAM_W_M = 0.23
DEFAULT_BEAM_D_M = 0.45
DEFAULT_SLAB_THICKNESS_M = 0.125
DEFAULT_FLOOR_HEIGHT_M = 3.0
DEFAULT_PLINTH_HEIGHT_M = 0.6
DEFAULT_FOOTING_L_M = 1.2
DEFAULT_FOOTING_B_M = 1.2
DEFAULT_FOOTING_D_M = 0.3
DEFAULT_EXT_WALL_M = 0.23
DEFAULT_INT_WALL_M = 0.115

# Column grid: 1 column per ~16 sqm of built-up
SQM_PER_COLUMN = 16.0

# Beam length per floor ≈ 2.5 × perimeter (rough thumb rule)
BEAM_LENGTH_PERIMETER_MULT = 2.5

# Cost stack defaults
EQUIPMENT_PCT = 2.5
OVERHEAD_PCT = 18.0
CONTINGENCY_PCT = 5.0
GST_PCT = 18.0

# ---------------------------------------------------------------------------
# Rate build-up (analysis of rates)
# ---------------------------------------------------------------------------
# Grey-structure BOQ unit rates are built up from material quantities × material
# rates + labor days × labor rates + a sundries/wastage %, so per-project rate
# overrides (material AND labor) flow into the headline total. See
# app/core/costing/rate_buildup.py and docs/rates_methodology.md.
#
# Labor productivity — man-days per unit of finished work. Proposed defaults in
# the CPWD DSR "analysis of rates" tradition; calibrate against local quotes.
# Role keys map to seed labor codes via LABOR_RATE_CODE below.
LABOR_COEFF = {
    "rcc_concreting_per_cum": {"mason": 0.17, "helper": 1.00},  # place + compact + cure
    "formwork_per_cum_rcc": {"carpenter": 0.45, "helper": 0.45},  # shuttering fix + strike
    "pcc_per_cum": {"mason": 0.10, "helper": 0.80},
    "steel_per_kg": {"bar_bender": 0.009},  # cut, bend, tie
    "excavation_per_cum": {"helper": 0.10},  # trimming/leveling; bulk dig by machine
    "brick_masonry_per_cum": {"mason": 0.90, "helper": 1.00},
    "aac_masonry_per_cum": {"mason": 0.55, "helper": 0.60},
    "plaster_internal_per_sqm": {"mason": 0.11, "helper": 0.08},
    "plaster_external_per_sqm": {"mason": 0.16, "helper": 0.12},
    "plaster_ceiling_per_sqm": {"mason": 0.13, "helper": 0.09},
}

# Role → seed labor rate code (buckets resolved by RateResolver).
LABOR_RATE_CODE = {
    "mason": "mason_skilled_day",
    "helper": "mason_helper_day",
    "carpenter": "carpenter_day",
    "bar_bender": "bar_bender_day",
    "painter": "painter_day",
}

# Fallback labor day-rates (INR) if a code is absent from the resolver.
LABOR_RATE_FALLBACK = {
    "mason_skilled_day": 1000.0,
    "mason_helper_day": 700.0,
    "carpenter_day": 1100.0,
    "bar_bender_day": 950.0,
    "painter_day": 900.0,
}

# Fallback material rates (INR) if a code is absent from the resolver.
MATERIAL_RATE_FALLBACK = {
    "cement_opc_53_bag": 400.0,
    "steel_tmt_fe500_kg": 68.0,
    "sand_river_cum": 2200.0,
    "aggregate_20mm_cum": 1350.0,
    "brick_red_per_1000": 9500.0,
    "brick_aac_cum": 3400.0,
    "brick_fly_ash_per_1000": 7500.0,
}

# Non-labor allowances (INR).
# Cost-stack split for composite lines that aren't built up (finishes, MEP,
# joinery). Used only to apportion the material/labor/equipment summary rows.
COMPOSITE_SPLIT = {"material": 0.60, "labor": 0.35, "equipment": 0.05}

FORMWORK_PLY_PER_CUM_RCC = 800.0  # shuttering ply/timber hire per cum of RCC
EXCAVATION_MACHINE_PER_CUM = 90.0  # machine excavation allowance per cum
AAC_ADHESIVE_PER_CUM = 900.0  # thin-bed adhesive per cum of AAC masonry
BINDING_WIRE_PCT = 1.0  # % of steel material cost for binding wire
SUNDRY_PCT = 3.0  # consumables + wastage, % on material cost

# Quality tier → ₹/sqft adjustment for finishes-only items not given individually
QUALITY_TIER_FLOOR_DEFAULT = {
    "basic": "ceramic",
    "standard": "vitrified",
    "premium": "marble_indian",
    "luxury": "marble_italian",
}
QUALITY_TIER_PAINT_DEFAULT = {
    "basic": "distemper",
    "standard": "emulsion",
    "premium": "premium_emulsion",
    "luxury": "premium_emulsion",
}
QUALITY_TIER_DOORS_DEFAULT = {
    "basic": "flush_aluminium",
    "standard": "wood_upvc",
    "premium": "teak_upvc",
    "luxury": "teak_aluminium",
}
