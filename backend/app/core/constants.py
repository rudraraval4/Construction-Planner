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

# Cement bags (50 kg) + sand (cum) per cum of MORTAR
MORTAR_MIX = {
    "1:3": {"cement_bags": 8.6, "sand_cum": 1.0},   # ceiling plaster
    "1:4": {"cement_bags": 6.0, "sand_cum": 1.0},   # plaster
    "1:6": {"cement_bags": 4.4, "sand_cum": 1.0},   # brickwork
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
BRICKS_PER_CUM = 500             # 230x115x75 + 10mm mortar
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
