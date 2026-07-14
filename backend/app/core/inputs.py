"""Resolve raw project + specs (sparse, user-provided) into a fully-defaulted
EngineInputs object that downstream calculations can trust."""

from dataclasses import dataclass
from math import sqrt

from app.core import constants as C
from app.models import Project, ProjectSpecs


@dataclass
class EngineInputs:
    # Identification
    project_id: int
    city: str | None
    state: str | None

    # Geometry (SI)
    total_bua_sqm: float  # all floors combined
    bua_per_floor_sqm: float
    floors: int
    floor_height_m: float
    perimeter_m: float  # external wall perimeter per floor

    # Structure
    concrete_grade: str  # M20/M25/M30
    steel_grade: str
    wall_material: str  # red_brick/aac/fly_ash
    wall_ext_m: float
    wall_int_m: float
    slab_thickness_m: float

    # Element sizes
    col_w_m: float
    col_d_m: float
    beam_w_m: float
    beam_d_m: float
    n_columns: int

    # Finishes (quality tier → fallback for missing items)
    quality_tier: str
    flooring_type: str
    door_window_type: str
    paint_type: str

    # MEP
    electrical_tier: str
    plumbing_tier: str

    # Carpet/usable area (assume 80% of BUA when not provided)
    carpet_area_sqm: float

    # Advanced overrides for custom material handling (None when not supplied)
    custom_cement_bags_per_cum: float | None
    custom_blocks_per_cum: float | None
    custom_mortar_fraction: float | None

    # Custom-tier rates (used only when the matching tier == "custom")
    custom_finishing_rate_per_sqft: float | None
    custom_electrical_lumpsum: float | None
    custom_plumbing_lumpsum: float | None

    # Defaults that were applied (for surfacing in the report)
    defaults_applied: list[str]


def _f(v, default, label, applied: list[str]) -> float:
    if v is None:
        applied.append(label)
        return float(default)
    return float(v)


def _i(v, default, label, applied: list[str]) -> int:
    if v is None:
        applied.append(label)
        return int(default)
    return int(v)


def _s(v, default, label, applied: list[str]) -> str:
    if not v:
        applied.append(label)
        return default
    return v


def _norm_wall(v, applied: list[str]) -> str:
    """Map free-form wall material text to a canonical key the engine recognises.

    Engineers may pick a dropdown value (red_brick/aac/fly_ash) or type their own
    (e.g. "AAC block", "Autoclaved Aerated Concrete", "Clay brick"). Without this,
    anything but the exact key falls back to red-brick density. Unrecognised
    materials are passed through verbatim so they still trigger the custom path.
    """
    if not v:
        applied.append("wall red_brick")
        return "red_brick"
    t = v.strip().lower()
    if t in ("red_brick", "aac", "fly_ash"):
        return t
    if "aac" in t or "aerated" in t or "autoclaved" in t:
        return "aac"
    if "fly" in t:
        return "fly_ash"
    if "red" in t or "clay" in t or "burnt" in t or t == "brick":
        return "red_brick"
    return v  # genuinely custom (e.g. "concrete block") — handled downstream


def build_inputs(project: Project, specs: ProjectSpecs | None) -> EngineInputs:
    applied: list[str] = []
    s = specs  # alias

    # ---- Geometry ----
    floors = _i(project.floors, 1, "floors=1", applied)

    if project.total_bua_sqft:
        total_bua_sqft = float(project.total_bua_sqft)
    elif project.bua_per_floor_sqft:
        total_bua_sqft = float(project.bua_per_floor_sqft) * floors
    elif project.plot_area_sqft:
        total_bua_sqft = float(project.plot_area_sqft) * 0.6 * floors
        applied.append("BUA assumed 60% of plot × floors")
    else:
        total_bua_sqft = 1000.0 * floors
        applied.append("BUA defaulted to 1000 sqft/floor")

    bua_per_floor_sqft = total_bua_sqft / floors
    total_bua_sqm = total_bua_sqft / C.SQFT_PER_SQM
    bua_per_floor_sqm = bua_per_floor_sqft / C.SQFT_PER_SQM

    # Perimeter from plot if available, else assume square footprint
    if project.plot_length_ft and project.plot_width_ft:
        peri_ft = 2 * (project.plot_length_ft + project.plot_width_ft)
        perimeter_m = peri_ft / 3.2808
    else:
        side_m = sqrt(bua_per_floor_sqm)
        perimeter_m = 4 * side_m
        applied.append("perimeter from sqrt(BUA per floor)")

    floor_height_m = (
        _f(
            s.floor_height_mm if s else None,
            C.DEFAULT_FLOOR_HEIGHT_M * 1000,
            "floor height 3000mm",
            applied,
        )
        / 1000
    )

    # ---- Structure ----
    concrete_grade = _s(s.concrete_grade if s else None, "M20", "concrete M20", applied)
    steel_grade = _s(s.steel_grade if s else None, "Fe500", "steel Fe500", applied)
    wall_material = _norm_wall(s.wall_material if s else None, applied)
    wall_ext_m = (
        _f(
            s.wall_thickness_external_mm if s else None,
            C.DEFAULT_EXT_WALL_M * 1000,
            "ext wall 230mm",
            applied,
        )
        / 1000
    )
    wall_int_m = (
        _f(
            s.wall_thickness_internal_mm if s else None,
            C.DEFAULT_INT_WALL_M * 1000,
            "int wall 115mm",
            applied,
        )
        / 1000
    )
    slab_thickness_m = (
        _f(
            s.slab_thickness_mm if s else None,
            C.DEFAULT_SLAB_THICKNESS_M * 1000,
            "slab 125mm",
            applied,
        )
        / 1000
    )

    # ---- Columns ----
    n_columns = max(4, round(bua_per_floor_sqm / C.SQM_PER_COLUMN))

    # ---- Finishes ----
    quality_tier = _s(s.quality_tier if s else None, "standard", "quality standard", applied)
    # "custom" has no preset finish defaults; fall back to standard for the
    # underlying types (the engine replaces these lines with a lump-sum allowance).
    default_tier = quality_tier if quality_tier in C.QUALITY_TIER_FLOOR_DEFAULT else "standard"
    flooring_type = _s(
        s.flooring_type if s else None,
        C.QUALITY_TIER_FLOOR_DEFAULT[default_tier],
        f"flooring {C.QUALITY_TIER_FLOOR_DEFAULT[default_tier]}",
        applied,
    )
    door_window_type = _s(
        s.door_window_type if s else None,
        C.QUALITY_TIER_DOORS_DEFAULT[default_tier],
        f"doors {C.QUALITY_TIER_DOORS_DEFAULT[default_tier]}",
        applied,
    )
    paint_type = _s(
        s.paint_type if s else None,
        C.QUALITY_TIER_PAINT_DEFAULT[default_tier],
        f"paint {C.QUALITY_TIER_PAINT_DEFAULT[default_tier]}",
        applied,
    )

    # ---- MEP ----
    # A custom quality tier must not cascade into the MEP tiers (there'd be no
    # preset rate); those default to standard unless explicitly set.
    mep_default = quality_tier if quality_tier != "custom" else "standard"
    electrical_tier = _s(
        s.electrical_tier if s else None, mep_default, f"electrical {mep_default}", applied
    )
    plumbing_tier = _s(
        s.plumbing_tier if s else None, mep_default, f"plumbing {mep_default}", applied
    )

    return EngineInputs(
        project_id=project.id,
        city=project.city,
        state=project.state,
        total_bua_sqm=total_bua_sqm,
        bua_per_floor_sqm=bua_per_floor_sqm,
        floors=floors,
        floor_height_m=floor_height_m,
        perimeter_m=perimeter_m,
        concrete_grade=concrete_grade,
        steel_grade=steel_grade,
        wall_material=wall_material,
        wall_ext_m=wall_ext_m,
        wall_int_m=wall_int_m,
        slab_thickness_m=slab_thickness_m,
        col_w_m=C.DEFAULT_COLUMN_W_M,
        col_d_m=C.DEFAULT_COLUMN_D_M,
        beam_w_m=C.DEFAULT_BEAM_W_M,
        beam_d_m=C.DEFAULT_BEAM_D_M,
        n_columns=n_columns,
        quality_tier=quality_tier,
        flooring_type=flooring_type,
        door_window_type=door_window_type,
        paint_type=paint_type,
        electrical_tier=electrical_tier,
        plumbing_tier=plumbing_tier,
        carpet_area_sqm=total_bua_sqm * 0.80,
        custom_cement_bags_per_cum=getattr(s, "custom_cement_bags_per_cum", None) if s else None,
        custom_blocks_per_cum=getattr(s, "custom_blocks_per_cum", None) if s else None,
        custom_mortar_fraction=getattr(s, "custom_mortar_fraction", None) if s else None,
        custom_finishing_rate_per_sqft=(
            getattr(s, "custom_finishing_rate_per_sqft", None) if s else None
        ),
        custom_electrical_lumpsum=getattr(s, "custom_electrical_lumpsum", None) if s else None,
        custom_plumbing_lumpsum=getattr(s, "custom_plumbing_lumpsum", None) if s else None,
        defaults_applied=applied,
    )
