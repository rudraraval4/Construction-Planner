"""Brickwork and plaster quantities."""

from app.core import constants as C
from app.core.inputs import EngineInputs


def _internal_wall_length_m(inp: EngineInputs) -> float:
    """Empirical: internal wall length ≈ 0.5 m per sqm of BUA per floor."""
    return inp.bua_per_floor_sqm * 0.5


def brickwork_cum(inp: EngineInputs) -> dict:
    """External + internal brick walls per floor × floors, minus openings."""
    ext_per_floor = inp.perimeter_m * inp.floor_height_m * inp.wall_ext_m
    int_per_floor = _internal_wall_length_m(inp) * inp.floor_height_m * inp.wall_int_m

    # Deduct ~10% for openings (doors, windows)
    ext_total = ext_per_floor * inp.floors * 0.90
    int_total = int_per_floor * inp.floors * 0.90

    return {
        "external": round(ext_total, 2),
        "internal": round(int_total, 2),
        "total": round(ext_total + int_total, 2),
    }


def plaster_sqm(inp: EngineInputs) -> dict:
    """Plaster areas: internal walls both sides + external + ceiling."""
    int_wall_len = _internal_wall_length_m(inp)
    # External walls: outside face only (inside is treated as internal)
    ext_face_area = inp.perimeter_m * inp.floor_height_m * inp.floors * 0.90
    # Internal: both sides of internal walls + inside of external walls
    int_wall_both_sides = int_wall_len * inp.floor_height_m * inp.floors * 2 * 0.90
    ext_wall_inside = inp.perimeter_m * inp.floor_height_m * inp.floors * 0.90
    internal_area = int_wall_both_sides + ext_wall_inside
    ceiling_area = inp.bua_per_floor_sqm * inp.floors
    return {
        "internal": round(internal_area, 2),
        "external": round(ext_face_area, 2),
        "ceiling": round(ceiling_area, 2),
        "total": round(internal_area + ext_face_area + ceiling_area, 2),
    }


def plaster_mortar_cum(plaster: dict) -> dict:
    """Wet mortar volume per surface."""
    return {
        "internal": round(plaster["internal"] * C.PLASTER_THICKNESS_M["internal"], 2),
        "external": round(plaster["external"] * C.PLASTER_THICKNESS_M["external"], 2),
        "ceiling": round(plaster["ceiling"] * C.PLASTER_THICKNESS_M["ceiling"], 2),
    }
