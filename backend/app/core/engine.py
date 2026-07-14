"""Main calculation orchestrator.

Pipeline:
  1. Build EngineInputs (apply defaults, convert units)
  2. Compute quantities (structural, walls, finishes)
  3. Aggregate materials
  4. Resolve rates (city → pan-India)
  5. Build BOQ items with quantity × rate = amount
  6. Build cost summary (material/labor/overhead/contingency/GST)
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from app.core import constants as C
from app.core.costing.materials import aggregate_materials
from app.core.costing.rates import RateResolver
from app.core.inputs import EngineInputs, build_inputs
from app.core.quantities import finishes as fin
from app.core.quantities import structural as st
from app.core.quantities import walls as wl
from app.models import Project, ProjectSpecs


@dataclass
class BOQRow:
    seq: int
    category: str
    description: str
    unit: str
    quantity: float
    rate: float
    amount: float
    notes: str | None = None

    def to_dict(self) -> dict:
        return {
            "sequence": self.seq,
            "category": self.category,
            "description": self.description,
            "unit": self.unit,
            "quantity": self.quantity,
            "rate": self.rate,
            "amount": self.amount,
            "notes": self.notes,
        }


@dataclass
class CalculationResult:
    inputs: EngineInputs
    boq: list[BOQRow] = field(default_factory=list)
    materials: dict = field(default_factory=dict)  # name → {qty, unit, rate, amount}
    rate_source: str = "pan_india"
    cost_summary: dict = field(default_factory=dict)


def _door_rate_code(door_type: str, role: str) -> str:
    """Map (door_window_type, role) → rate code."""
    if role == "main":
        return "door_main_each"
    if role == "bathroom":
        return "door_bathroom_pvc_each"
    # internal door rates by tier
    return {
        "flush_aluminium": "door_internal_flush_each",
        "wood_upvc": "door_internal_wood_each",
        "teak_upvc": "door_internal_teak_each",
        "teak_aluminium": "door_internal_teak_each",
    }.get(door_type, "door_internal_wood_each")


def _window_code(door_window_type: str) -> str:
    return "window_upvc_sqft" if "upvc" in door_window_type else "window_aluminium_sqft"


KNOWN_FLOORING = {"ceramic", "vitrified", "granite", "marble_indian", "marble_italian", "wood"}
KNOWN_PAINT = {"distemper", "emulsion", "premium_emulsion", "textured"}
KNOWN_DOOR_WINDOW = {"flush_aluminium", "wood_upvc", "teak_upvc", "teak_aluminium"}
KNOWN_CONCRETE = {"M15", "M20", "M25", "M30"}
KNOWN_WALL = {"red_brick", "aac", "fly_ash"}


def _add_mep(
    add: Callable[..., None],
    inp: EngineInputs,
    rates: RateResolver,
    bua_sqft: float,
    *,
    category: str,
    tier: str,
    lumpsum: float | None,
    rate_code: str,
    label: str,
    note: str,
) -> None:
    """Add an MEP BOQ line.

    Preset tiers cost per sqft of BUA. A "custom" tier is a single lump sum for
    the whole project (quantity = 1). If a custom tier is selected without a
    lump sum, fall back to the standard-tier rate and flag it.
    """
    if tier == "custom":
        if lumpsum:
            add(
                category,
                f"{label} — custom (lump sum for project)",
                "lump sum",
                1,
                float(lumpsum),
                note,
            )
            return
        rate_code = rate_code.replace("_custom_", "_standard_")
        inp.defaults_applied.append(
            f"{category} tier is custom but no lump sum was supplied — "
            "standard-tier rate applied"
        )
        tier = "standard"

    add(
        category,
        f"{label} — {tier} tier (lump sum)",
        "sqft",
        bua_sqft,
        rates.must(rate_code),
        note,
    )


def calculate(project: Project, specs: ProjectSpecs | None) -> CalculationResult:
    import json as _json

    inp = build_inputs(project, specs)
    try:
        overrides = _json.loads(project.rate_overrides or "{}")
    except (ValueError, TypeError):
        overrides = {}
    rates = RateResolver(city=inp.city, state=inp.state, overrides=overrides)

    rcc = st.total_rcc_cum(inp)
    pcc = st.pcc_cum(inp)
    excav = st.excavation_cum(inp)
    bricks = wl.brickwork_cum(inp)
    plaster = wl.plaster_sqm(inp)
    plaster_mortar = wl.plaster_mortar_cum(plaster)

    matls = aggregate_materials(inp, rcc, pcc, bricks, plaster_mortar)

    # ===== Build BOQ =====
    boq: list[BOQRow] = []
    seq = 0

    def add(cat, desc, unit, qty, rate, notes=None):
        nonlocal seq
        seq += 1
        amt = round(qty * rate, 2)
        boq.append(BOQRow(seq, cat, desc, unit, round(qty, 2), round(rate, 2), amt, notes))

    # --- Earthwork ---
    add(
        "Earthwork",
        "Excavation in ordinary soil for foundations",
        "cum",
        excav,
        180.0,
        "Includes lift up to 1.5m and disposal within 50m",
    )

    # --- PCC ---
    add("Concrete", "PCC M10 (1:3:6) under footings and plinth beams", "cum", pcc, 4500.0)

    # --- RCC by element (rate from materials + labor — using ready-mix benchmark) ---
    if inp.concrete_grade not in KNOWN_CONCRETE:
        if inp.custom_cement_bags_per_cum:
            inp.defaults_applied.append(
                f"Concrete grade '{inp.concrete_grade}' is custom — using your "
                f"{inp.custom_cement_bags_per_cum} cement bags/cum for material aggregation. "
                "Set the per-cum rate in Customize."
            )
        else:
            inp.defaults_applied.append(
                f"Concrete grade '{inp.concrete_grade}' is custom — using M20 mix proportions "
                "(supply cement bags/cum in Structure step for accurate material counts)"
            )
    rcc_rate = rates.get(f"rmc_{inp.concrete_grade.lower()}_cum") or 6000.0
    add("Concrete", f"RCC {inp.concrete_grade} footings", "cum", rcc["footing"], rcc_rate)
    add("Concrete", f"RCC {inp.concrete_grade} columns", "cum", rcc["column"], rcc_rate)
    add("Concrete", f"RCC {inp.concrete_grade} beams", "cum", rcc["beam"], rcc_rate)
    add("Concrete", f"RCC {inp.concrete_grade} slabs", "cum", rcc["slab"], rcc_rate)
    add("Concrete", f"RCC {inp.concrete_grade} staircase", "cum", rcc["staircase"], rcc_rate)
    add("Concrete", f"RCC {inp.concrete_grade} lintels/sunshades", "cum", rcc["lintel"], rcc_rate)

    # --- Steel ---
    steel_rate = rates.must("steel_tmt_fe500_kg")
    add(
        "Reinforcement",
        f"TMT {inp.steel_grade} steel — bending, cutting, tying",
        "kg",
        matls["steel_kg"],
        steel_rate,
    )

    # --- Brickwork ---
    if inp.wall_material not in KNOWN_WALL:
        if inp.custom_blocks_per_cum:
            extras = []
            if inp.custom_mortar_fraction:
                extras.append(f"mortar fraction {inp.custom_mortar_fraction}")
            inp.defaults_applied.append(
                f"Wall material '{inp.wall_material}' is custom — using your "
                f"{inp.custom_blocks_per_cum} blocks/cum"
                + (f" and {', '.join(extras)}" if extras else "")
                + ". Set per-cum rate in Customize."
            )
        else:
            inp.defaults_applied.append(
                f"Wall material '{inp.wall_material}' is custom — using red-brick density "
                "(supply blocks/cum in Structure step for accurate material counts)"
            )
    if inp.wall_material == "aac":
        aac_rate = rates.must("brick_aac_cum")
        add(
            "Masonry",
            "AAC block masonry (external + internal)",
            "cum",
            bricks["total"],
            aac_rate + 1200,
            "Includes labor",
        )
    elif inp.wall_material == "fly_ash":
        fa_rate = rates.get("brick_fly_ash_per_1000") or rates.must("brick_red_per_1000")
        add(
            "Masonry",
            "Fly ash brick masonry (external + internal)",
            "cum",
            bricks["total"],
            (fa_rate / 1000) * C.BRICKS_PER_CUM + 2200,
            "Includes mortar + labor",
        )
    else:
        red_rate = rates.must("brick_red_per_1000")
        add(
            "Masonry",
            "Red brick masonry (external + internal)",
            "cum",
            bricks["total"],
            (red_rate / 1000) * C.BRICKS_PER_CUM + 2400,
            "Includes CM 1:6 mortar + labor",
        )

    # --- Plaster ---
    add("Plaster", "Internal plaster (CM 1:4, 12 mm)", "sqm", plaster["internal"], 220.0)
    add("Plaster", "External plaster (CM 1:4, 20 mm, 2 coats)", "sqm", plaster["external"], 340.0)
    add("Plaster", "Ceiling plaster (CM 1:3, 6 mm)", "sqm", plaster["ceiling"], 180.0)

    bua_sqft = inp.total_bua_sqm * C.SQFT_PER_SQM

    # --- Finishes: flooring, painting, joinery ---
    # A "custom" quality tier replaces every itemized finish line with a single
    # engineer-supplied allowance (₹ per sqft of BUA).
    if inp.quality_tier == "custom" and inp.custom_finishing_rate_per_sqft:
        finish_rate = float(inp.custom_finishing_rate_per_sqft)
        add(
            "Finishes",
            "Finishing allowance — custom (flooring, painting, doors & windows)",
            "sqft",
            round(bua_sqft, 2),
            finish_rate,
            "Lump-sum allowance replacing itemized flooring, painting and joinery",
        )
        inp.defaults_applied.append(
            f"Quality tier is custom — finishing costed as an allowance of "
            f"₹{finish_rate:g}/sqft (itemized flooring/painting/joinery omitted)"
        )
    else:
        # --- Flooring ---
        flooring_is_custom = inp.flooring_type not in KNOWN_FLOORING
        floor_rate = rates.get(f"flooring_{inp.flooring_type}") or rates.must("flooring_vitrified")
        flr_sqft = fin.flooring_sqft(inp)
        floor_note = "Includes adhesive, grout, skirting, labor"
        if flooring_is_custom:
            floor_note = (
                f"Custom selection '{inp.flooring_type}' — using vitrified-tile fallback rate. "
                "Adjust via Customize > Materials."
            )
            inp.defaults_applied.append(
                f"Flooring '{inp.flooring_type}' is custom — fallback rate applied "
                "(set actual rate in Customize)"
            )
        add(
            "Flooring",
            f"Flooring — {inp.flooring_type} (carpet area)",
            "sqft",
            flr_sqft,
            floor_rate,
            floor_note,
        )

        # --- Painting ---
        paint_areas = fin.paint_areas_sqft(plaster)
        paint_is_custom = inp.paint_type not in KNOWN_PAINT
        paint_int_rate = rates.get(f"paint_{inp.paint_type}") or rates.must("paint_emulsion")
        paint_note = "Primer + 2 coats"
        if paint_is_custom:
            paint_note = (
                f"Custom paint '{inp.paint_type}' — using emulsion fallback rate. "
                "Adjust via Customize > Materials."
            )
            inp.defaults_applied.append(
                f"Paint '{inp.paint_type}' is custom — fallback rate applied "
                "(set actual rate in Customize)"
            )
        add(
            "Painting",
            f"Internal paint — {inp.paint_type}",
            "sqft",
            paint_areas["internal"],
            paint_int_rate,
            paint_note,
        )
        add(
            "Painting",
            "External paint — weatherproof emulsion",
            "sqft",
            paint_areas["external"],
            rates.must("paint_external_emulsion"),
            "Primer + 2 coats weatherproof",
        )

        # --- Doors & Windows ---
        doors = fin.doors_count(inp)
        win_sqft = fin.windows_sqft(inp)
        vents = fin.ventilators_count(inp)
        add(
            "Joinery",
            "Main entrance door (premium hardwood)",
            "nos",
            doors["main"],
            rates.must("door_main_each"),
        )
        dw_is_custom = inp.door_window_type not in KNOWN_DOOR_WINDOW
        if dw_is_custom:
            inp.defaults_applied.append(
                f"Doors/Windows '{inp.door_window_type}' is custom — "
                "wood+UPVC fallback rate applied"
            )
        int_door_code = _door_rate_code(inp.door_window_type, "internal")
        door_label = f"Internal doors ({inp.door_window_type})"
        if dw_is_custom:
            door_label += " — custom, fallback rate"
        add("Joinery", door_label, "nos", doors["internal"], rates.must(int_door_code))
        add(
            "Joinery",
            "Bathroom doors (PVC)",
            "nos",
            doors["bathroom"],
            rates.must("door_bathroom_pvc_each"),
        )
        win_rate = rates.must(_window_code(inp.door_window_type))
        add("Joinery", "Windows (with frame, glazing, grills)", "sqft", win_sqft, win_rate)
        add("Joinery", "Ventilators (bath/kitchen)", "nos", vents, rates.must("ventilator_each"))

    # --- MEP ---
    # Preset tiers are costed per sqft of BUA; a "custom" tier is a single
    # engineer-supplied lump sum for the whole project (quantity = 1).
    _add_mep(
        add,
        inp,
        rates,
        bua_sqft,
        category="Electrical",
        tier=inp.electrical_tier,
        lumpsum=inp.custom_electrical_lumpsum,
        rate_code=f"electrical_{inp.electrical_tier}_per_sqft_bua",
        label="Electrical works",
        note="Wiring, switches, fixtures, panel, earthing",
    )
    _add_mep(
        add,
        inp,
        rates,
        bua_sqft,
        category="Plumbing",
        tier=inp.plumbing_tier,
        lumpsum=inp.custom_plumbing_lumpsum,
        rate_code=f"plumbing_{inp.plumbing_tier}_per_sqft_bua",
        label="Plumbing works",
        note="Pipes, sanitaryware, fittings, water tank",
    )

    # ===== Materials with rates =====
    mat_records: dict[str, dict[str, Any]] = {}

    def mat(name, qty, unit, rate_code, label):
        rate = rates.get(rate_code) or 0.0
        amt = qty / 1000 * rate if rate_code == "brick_red_per_1000" and qty > 0 else qty * rate
        mat_records[name] = {
            "material": label,
            "quantity": round(qty, 2),
            "unit": unit,
            "rate": rate,
            "amount": round(amt, 2),
        }

    mat("cement", matls["cement_bags"], "bag", "cement_opc_53_bag", "OPC 53 Cement")
    mat("steel", matls["steel_kg"], "kg", "steel_tmt_fe500_kg", "TMT Fe500 Steel")
    mat("sand", matls["sand_cum"], "cum", "sand_river_cum", "River Sand")
    mat("aggregate", matls["aggregate_cum"], "cum", "aggregate_20mm_cum", "20mm Aggregate")
    if matls["bricks_nos"]:
        mat("bricks", matls["bricks_nos"], "nos", "brick_red_per_1000", "Red Bricks")
    if matls["aac_cum"]:
        mat("aac", matls["aac_cum"], "cum", "brick_aac_cum", "AAC Blocks")
    mat("water", matls["water_kl"], "kl", "water_kl", "Construction Water")

    # ===== Cost summary =====
    direct = sum(r.amount for r in boq)
    overhead = round(direct * C.OVERHEAD_PCT / 100, 2)
    subtotal = direct + overhead
    contingency = round(subtotal * C.CONTINGENCY_PCT / 100, 2)
    pre_tax = subtotal + contingency
    gst = round(pre_tax * C.GST_PCT / 100, 2)
    total = pre_tax + gst

    # Rough split: materials ≈ 55%, labor ≈ 35%, equipment ≈ 10% of direct
    material_cost = round(direct * 0.55, 2)
    labor_cost = round(direct * 0.35, 2)
    equipment_cost = round(direct * 0.10, 2)

    bua_sqft_total = inp.total_bua_sqm * C.SQFT_PER_SQM
    cost_per_sqft = round(total / bua_sqft_total, 2) if bua_sqft_total else 0.0

    return CalculationResult(
        inputs=inp,
        boq=boq,
        materials=mat_records,
        rate_source=rates.describe(),
        cost_summary={
            "material_cost": material_cost,
            "labor_cost": labor_cost,
            "equipment_cost": equipment_cost,
            "subtotal": round(direct, 2),
            "overhead_percent": C.OVERHEAD_PCT,
            "overhead_amount": overhead,
            "contingency_percent": C.CONTINGENCY_PCT,
            "contingency_amount": contingency,
            "gst_percent": C.GST_PCT,
            "gst_amount": gst,
            "total_cost": round(total, 2),
            "cost_per_sqft": cost_per_sqft,
            "rate_source": rates.describe(),
            "defaults_applied": inp.defaults_applied,
        },
    )
