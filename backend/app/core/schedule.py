"""Schedule generator.

Produces phase-based activities with durations derived from quantities + BUA,
linked by predecessors. Computes start/end day offsets from project day 0.
"""

from dataclasses import dataclass, field

from app.core.inputs import EngineInputs


@dataclass
class Activity:
    key: str
    name: str
    phase: str
    duration_days: int
    predecessors: list[str] = field(default_factory=list)
    parallel_hint: str | None = None
    start_day: int = 0
    end_day: int = 0

    def to_dict(self) -> dict:
        return {
            "key": self.key,
            "name": self.name,
            "phase": self.phase,
            "duration_days": self.duration_days,
            "predecessors": self.predecessors,
            "parallel_hint": self.parallel_hint,
            "start_day": self.start_day,
            "end_day": self.end_day,
        }


def _scale(base: int, bua_sqft: float, ref: float = 1500) -> int:
    """Scale duration roughly linearly with BUA, with a floor."""
    return max(base // 2, round(base * (bua_sqft / ref)))


def generate_schedule(inp: EngineInputs, total_bua_sqft: float) -> list[Activity]:
    """Return list of activities with computed start/end days (sequential resolution)."""
    F = inp.floors
    A: list[Activity] = []

    A.append(Activity("mobilization", "Mobilization & site office setup", "Pre-construction", 5))
    A.append(
        Activity("layout", "Survey, marking & layout", "Pre-construction", 3, ["mobilization"])
    )

    A.append(
        Activity(
            "excavation",
            "Excavation & soil disposal",
            "Substructure",
            _scale(8, total_bua_sqft),
            ["layout"],
        )
    )
    A.append(Activity("pcc", "PCC bedding under footings", "Substructure", 5, ["excavation"]))
    A.append(
        Activity(
            "footings",
            "Footings & column starters",
            "Substructure",
            _scale(10, total_bua_sqft),
            ["pcc"],
        )
    )
    A.append(
        Activity(
            "plinth",
            "Plinth beams & filling",
            "Substructure",
            _scale(12, total_bua_sqft),
            ["footings"],
        )
    )

    # Superstructure — one cycle per floor (columns → beam+slab)
    last_floor_key = "plinth"
    for i in range(F):
        col = f"columns_f{i}"
        slab = f"slab_f{i}"
        A.append(
            Activity(
                col,
                f"Floor {i} columns & shuttering",
                "Superstructure",
                _scale(14, total_bua_sqft / F, ref=900),
                [last_floor_key],
            )
        )
        A.append(
            Activity(
                slab,
                f"Floor {i} beams + slab pour + curing",
                "Superstructure",
                _scale(18, total_bua_sqft / F, ref=900),
                [col],
            )
        )
        last_floor_key = slab

    A.append(
        Activity(
            "brickwork",
            "Brick / block masonry (all floors)",
            "Walls",
            _scale(28, total_bua_sqft),
            [last_floor_key],
        )
    )

    # Parallel first-fix MEP starts midway through brickwork
    A.append(
        Activity(
            "elec_first_fix",
            "Electrical first-fix (conduits, chasing)",
            "MEP first fix",
            _scale(18, total_bua_sqft),
            ["brickwork"],
            parallel_hint="overlaps plumbing first-fix",
        )
    )
    A.append(
        Activity(
            "plumb_first_fix",
            "Plumbing first-fix (lines, drains)",
            "MEP first fix",
            _scale(18, total_bua_sqft),
            ["brickwork"],
            parallel_hint="overlaps electrical first-fix",
        )
    )

    A.append(
        Activity(
            "plaster_internal",
            "Internal plaster",
            "Finishing",
            _scale(22, total_bua_sqft),
            ["elec_first_fix", "plumb_first_fix"],
        )
    )
    A.append(
        Activity(
            "plaster_external",
            "External plaster",
            "Finishing",
            _scale(18, total_bua_sqft),
            ["brickwork"],
        )
    )

    A.append(
        Activity(
            "doors_windows",
            "Door & window frames + shutters",
            "Finishing",
            _scale(20, total_bua_sqft),
            ["plaster_internal"],
        )
    )
    A.append(
        Activity(
            "flooring",
            "Flooring & dado tiling",
            "Finishing",
            _scale(22, total_bua_sqft),
            ["plaster_internal"],
        )
    )

    A.append(
        Activity(
            "painting_internal",
            "Internal painting (primer + 2 coats)",
            "Finishing",
            _scale(15, total_bua_sqft),
            ["flooring", "doors_windows"],
        )
    )
    A.append(
        Activity(
            "painting_external",
            "External painting (weatherproof)",
            "Finishing",
            _scale(12, total_bua_sqft),
            ["plaster_external"],
        )
    )

    A.append(
        Activity(
            "elec_second_fix",
            "Electrical second-fix & fixtures",
            "MEP second fix",
            _scale(12, total_bua_sqft),
            ["painting_internal"],
        )
    )
    A.append(
        Activity(
            "plumb_second_fix",
            "Plumbing second-fix & sanitaryware",
            "MEP second fix",
            _scale(12, total_bua_sqft),
            ["painting_internal"],
        )
    )

    A.append(
        Activity(
            "cleanup",
            "Snagging, cleanup & rectifications",
            "Handover",
            7,
            ["elec_second_fix", "plumb_second_fix", "painting_external"],
        )
    )
    A.append(Activity("handover", "Final inspection & handover", "Handover", 3, ["cleanup"]))

    # ---- Resolve start/end days topologically ----
    by_key = {a.key: a for a in A}
    resolved: set[str] = set()

    def resolve(a: Activity):
        if a.key in resolved:
            return
        if a.predecessors:
            for p in a.predecessors:
                resolve(by_key[p])
            a.start_day = max(by_key[p].end_day for p in a.predecessors)
        else:
            a.start_day = 0
        a.end_day = a.start_day + a.duration_days
        resolved.add(a.key)

    for a in A:
        resolve(a)

    return A


def schedule_summary(activities: list[Activity]) -> dict:
    total_days = max((a.end_day for a in activities), default=0)
    return {
        "total_days": total_days,
        "total_months": round(total_days / 30.0, 1),
        "activity_count": len(activities),
        "phases": sorted({a.phase for a in activities}),
    }
