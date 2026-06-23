"""Aggregate quantities → material requirements (cement, steel, sand, agg, bricks)."""

from app.core import constants as C
from app.core.inputs import EngineInputs


def aggregate_materials(
    inp: EngineInputs,
    rcc_breakdown: dict,
    pcc_cum: float,
    brick_breakdown: dict,
    plaster_mortar: dict,
) -> dict:
    """Returns dict: material → quantity in their natural units."""

    rcc_total = rcc_breakdown["total"]
    base_mix = C.CONCRETE_MIX.get(inp.concrete_grade) or C.CONCRETE_MIX["M20"]
    pcc_mix = C.CONCRETE_MIX["M10"]

    # If the engineer supplied a custom cement-bags-per-cum (for an unrecognised
    # grade like M35), scale the M20 baseline proportionally so sand/aggregate
    # ratios remain coherent.
    if inp.custom_cement_bags_per_cum and inp.concrete_grade not in C.CONCRETE_MIX:
        scale = inp.custom_cement_bags_per_cum / base_mix["cement_bags"]
        mix = {
            "cement_bags": inp.custom_cement_bags_per_cum,
            "sand_cum": base_mix["sand_cum"] / max(scale, 0.5),  # more cement → less sand
            "agg_cum": base_mix["agg_cum"],  # aggregate proportion is fairly stable
        }
    else:
        mix = base_mix

    # Cement
    cement_concrete = rcc_total * mix["cement_bags"] + pcc_cum * pcc_mix["cement_bags"]
    # Brick/block mortar. AAC uses thin-bed adhesive (much less); brick uses CM 1:6.
    # Engineer-supplied fraction wins for genuinely custom materials.
    if inp.custom_mortar_fraction and inp.wall_material not in ("red_brick", "aac", "fly_ash"):
        mortar_fraction = inp.custom_mortar_fraction
    elif inp.wall_material == "aac":
        mortar_fraction = C.MORTAR_PER_AAC_CUM
    else:
        mortar_fraction = C.MORTAR_PER_BRICKWORK_CUM
    brick_mortar_cum = brick_breakdown["total"] * mortar_fraction
    cement_brick_mortar = brick_mortar_cum * C.MORTAR_MIX["1:6"]["cement_bags"]
    # Plaster mortar: internal+external use 1:4, ceiling 1:3 (dry volume factor)
    plaster_int_dry = plaster_mortar["internal"] * C.MORTAR_DRY_VOLUME_FACTOR
    plaster_ext_dry = plaster_mortar["external"] * C.MORTAR_DRY_VOLUME_FACTOR
    plaster_ceil_dry = plaster_mortar["ceiling"] * C.MORTAR_DRY_VOLUME_FACTOR
    cement_plaster = (
        (plaster_int_dry + plaster_ext_dry) * C.MORTAR_MIX["1:4"]["cement_bags"]
        + plaster_ceil_dry * C.MORTAR_MIX["1:3"]["cement_bags"]
    )
    total_cement_bags = cement_concrete + cement_brick_mortar + cement_plaster

    # Steel
    steel_kg = sum(
        rcc_breakdown[e] * C.STEEL_KG_PER_CUM[e]
        for e in ("footing", "column", "beam", "slab", "staircase", "lintel")
    )

    # Sand
    sand_concrete = rcc_total * mix["sand_cum"] + pcc_cum * pcc_mix["sand_cum"]
    sand_brick_mortar = brick_mortar_cum * C.MORTAR_MIX["1:6"]["sand_cum"]
    sand_plaster = (
        (plaster_int_dry + plaster_ext_dry) * C.MORTAR_MIX["1:4"]["sand_cum"]
        + plaster_ceil_dry * C.MORTAR_MIX["1:3"]["sand_cum"]
    )
    total_sand_cum = sand_concrete + sand_brick_mortar + sand_plaster

    # Aggregate
    total_agg_cum = rcc_total * mix["agg_cum"] + pcc_cum * pcc_mix["agg_cum"]

    # Bricks (depends on wall material)
    bricks_nos = 0
    aac_cum = 0.0
    if inp.wall_material == "aac":
        aac_cum = brick_breakdown["total"]
    elif inp.wall_material in ("red_brick", "fly_ash"):
        bricks_nos = brick_breakdown["total"] * C.BRICKS_PER_CUM
    elif inp.custom_blocks_per_cum:
        # Custom wall material with engineer-supplied block density
        bricks_nos = brick_breakdown["total"] * inp.custom_blocks_per_cum
    else:
        # Unknown material with no override — fall back to red brick density
        bricks_nos = brick_breakdown["total"] * C.BRICKS_PER_CUM

    # Water (rough: 200 L per cum of concrete + brickwork + plaster)
    water_kl = (
        rcc_total + brick_breakdown["total"] + sum(plaster_mortar.values())
    ) * 0.2

    return {
        "cement_bags": round(total_cement_bags, 1),
        "steel_kg": round(steel_kg, 1),
        "sand_cum": round(total_sand_cum, 2),
        "aggregate_cum": round(total_agg_cum, 2),
        "bricks_nos": int(round(bricks_nos)) if bricks_nos else 0,
        "aac_cum": round(aac_cum, 2),
        "water_kl": round(water_kl, 1),
    }
