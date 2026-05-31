"""Structural quantity calculations: excavation, PCC, RCC, steel."""

from app.core import constants as C
from app.core.inputs import EngineInputs


def excavation_cum(inp: EngineInputs) -> float:
    """Footing excavation + plinth beam trench."""
    foot_l = C.DEFAULT_FOOTING_L_M + 0.3   # working space
    foot_b = C.DEFAULT_FOOTING_B_M + 0.3
    foot_d = C.DEFAULT_FOOTING_D_M
    footing_excav = foot_l * foot_b * foot_d * inp.n_columns
    plinth_excav = inp.perimeter_m * 0.3 * 0.6
    return round(footing_excav + plinth_excav, 2)


def pcc_cum(inp: EngineInputs) -> float:
    """M10 PCC under footings + plinth beams (100 mm thick)."""
    under_footings = (
        (C.DEFAULT_FOOTING_L_M + 0.15)
        * (C.DEFAULT_FOOTING_B_M + 0.15)
        * 0.1
        * inp.n_columns
    )
    under_plinth = inp.perimeter_m * 0.30 * 0.1
    return round(under_footings + under_plinth, 2)


def footing_concrete_cum(inp: EngineInputs) -> float:
    return round(
        C.DEFAULT_FOOTING_L_M * C.DEFAULT_FOOTING_B_M * C.DEFAULT_FOOTING_D_M * inp.n_columns,
        2,
    )


def column_concrete_cum(inp: EngineInputs) -> float:
    """Column = cross-section × (floor_height × floors + plinth)."""
    total_height = inp.floor_height_m * inp.floors + C.DEFAULT_PLINTH_HEIGHT_M
    return round(inp.n_columns * inp.col_w_m * inp.col_d_m * total_height, 2)


def beam_concrete_cum(inp: EngineInputs) -> float:
    """Beam length ≈ 2.5 × perimeter per floor."""
    beam_length_total = C.BEAM_LENGTH_PERIMETER_MULT * inp.perimeter_m * inp.floors
    return round(beam_length_total * inp.beam_w_m * inp.beam_d_m, 2)


def slab_concrete_cum(inp: EngineInputs) -> float:
    return round(inp.bua_per_floor_sqm * inp.slab_thickness_m * inp.floors, 2)


def staircase_concrete_cum(inp: EngineInputs) -> float:
    return round(2.0 * max(1, inp.floors - 1), 2)


def lintel_concrete_cum(inp: EngineInputs) -> float:
    """Lintels + sunshades — small fixed amount per floor."""
    return round(0.5 * inp.floors, 2)


def total_rcc_cum(inp: EngineInputs) -> dict:
    """Returns breakdown + total RCC volume."""
    items = {
        "footing": footing_concrete_cum(inp),
        "column": column_concrete_cum(inp),
        "beam": beam_concrete_cum(inp),
        "slab": slab_concrete_cum(inp),
        "staircase": staircase_concrete_cum(inp),
        "lintel": lintel_concrete_cum(inp),
    }
    items["total"] = round(sum(items.values()), 2)
    return items


def steel_kg_by_element(rcc_breakdown: dict) -> dict:
    """Steel reinforcement in kg per RCC element using IS 456 thumb rules."""
    return {
        elem: round(rcc_breakdown[elem] * C.STEEL_KG_PER_CUM[elem], 1)
        for elem in ("footing", "column", "beam", "slab", "staircase", "lintel")
    }
