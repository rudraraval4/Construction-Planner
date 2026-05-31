"""Flooring, painting, doors, windows."""

from app.core import constants as C
from app.core.inputs import EngineInputs


def flooring_sqft(inp: EngineInputs) -> float:
    """Carpet area for flooring (~80% of BUA)."""
    return round(inp.carpet_area_sqm * C.SQFT_PER_SQM, 1)


def paint_areas_sqft(plaster_sqm_breakdown: dict) -> dict:
    """Paintable surface = plaster area, in sqft."""
    return {
        "internal": round(
            (plaster_sqm_breakdown["internal"] + plaster_sqm_breakdown["ceiling"]) * C.SQFT_PER_SQM,
            1,
        ),
        "external": round(plaster_sqm_breakdown["external"] * C.SQFT_PER_SQM, 1),
    }


def estimate_room_count(bua_sqft: float) -> dict:
    """Estimate BHK + bath count from total BUA."""
    if bua_sqft < 700:
        return {"bhk": 1, "rooms": 2, "baths": 1, "kitchen": 1}
    if bua_sqft < 1100:
        return {"bhk": 2, "rooms": 3, "baths": 2, "kitchen": 1}
    if bua_sqft < 1700:
        return {"bhk": 3, "rooms": 4, "baths": 3, "kitchen": 1}
    if bua_sqft < 2500:
        return {"bhk": 4, "rooms": 5, "baths": 4, "kitchen": 1}
    return {"bhk": 5, "rooms": 6, "baths": 5, "kitchen": 2}


def doors_count(inp: EngineInputs) -> dict:
    """Per floor: 1 main (ground only) + 1 per room + 1 per bath (PVC)."""
    bua_sqft_per_floor = inp.bua_per_floor_sqm * C.SQFT_PER_SQM
    rooms = estimate_room_count(bua_sqft_per_floor)
    internal_per_floor = rooms["rooms"] + 1  # +1 for kitchen
    bath_per_floor = rooms["baths"]
    return {
        "main": 1,
        "internal": internal_per_floor * inp.floors,
        "bathroom": bath_per_floor * inp.floors,
    }


def windows_sqft(inp: EngineInputs) -> float:
    """Each habitable room gets 4'×4' window."""
    bua_sqft_per_floor = inp.bua_per_floor_sqm * C.SQFT_PER_SQM
    rooms = estimate_room_count(bua_sqft_per_floor)
    n_windows_per_floor = rooms["rooms"]
    return round(n_windows_per_floor * inp.floors * 16, 1)  # 4×4=16 sqft each


def ventilators_count(inp: EngineInputs) -> int:
    bua_sqft_per_floor = inp.bua_per_floor_sqm * C.SQFT_PER_SQM
    rooms = estimate_room_count(bua_sqft_per_floor)
    return (rooms["baths"] + rooms["kitchen"]) * inp.floors
