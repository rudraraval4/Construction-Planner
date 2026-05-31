"""Compliance checklist generator for Indian construction.

Returns approvals/NOCs/inspections required, city-aware where possible.
"""

from dataclasses import dataclass
from app.core.inputs import EngineInputs


@dataclass
class ComplianceTemplate:
    code: str
    title: str
    description: str
    phase: str            # pre / during / post
    authority: str
    priority: str         # high / medium / low

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "title": self.title,
            "description": self.description,
            "phase": self.phase,
            "authority": self.authority,
            "priority": self.priority,
        }


# Municipal-body lookup
CITY_AUTHORITIES = {
    "Mumbai": "MCGM (BrihanMumbai Municipal Corporation)",
    "Pune": "PMC (Pune Municipal Corporation)",
    "Bangalore": "BBMP (Bruhat Bengaluru Mahanagara Palike)",
    "Bengaluru": "BBMP (Bruhat Bengaluru Mahanagara Palike)",
    "Hyderabad": "GHMC (Greater Hyderabad Municipal Corporation)",
    "Delhi": "MCD / DDA (depending on zone)",
    "Chennai": "CMC (Greater Chennai Corporation)",
    "Kolkata": "KMC (Kolkata Municipal Corporation)",
    "Ahmedabad": "AMC (Ahmedabad Municipal Corporation)",
    "Jaipur": "JMC (Jaipur Municipal Corporation)",
}


def municipal_authority(city: str | None) -> str:
    return CITY_AUTHORITIES.get(city or "", "Local Municipal Corporation / Town Planning Dept")


def is_rera_applicable(inp: EngineInputs) -> bool:
    """RERA threshold: plot >500 sqm OR > 8 units (heuristic — small homes excluded)."""
    bua_sqm = inp.total_bua_sqm
    # Rough proxy: BUA > 500 sqm (~5380 sqft) likely needs RERA
    return bua_sqm > 500


def generate_compliance(inp: EngineInputs, project_type: str | None) -> list[ComplianceTemplate]:
    auth = municipal_authority(inp.city)
    state = inp.state or "State"
    items: list[ComplianceTemplate] = []

    # ===== PRE-CONSTRUCTION =====
    items += [
        ComplianceTemplate(
            "title_clearance",
            "Title clearance & due diligence",
            "Engage a property lawyer to verify ownership, encumbrance certificate, and clear title (last 30 years).",
            "Pre-construction",
            "Property Lawyer",
            "high",
        ),
        ComplianceTemplate(
            "land_survey",
            "Land survey & soil test",
            "Topographic survey + geotechnical soil bearing capacity report (IS 1892 procedures).",
            "Pre-construction",
            "Licensed surveyor + geotech consultant",
            "high",
        ),
        ComplianceTemplate(
            "khata_records",
            "Property records (Khata / 7-12 extract / equivalent)",
            f"Confirm property records are clean and tax dues paid with {auth}.",
            "Pre-construction",
            auth,
            "high",
        ),
        ComplianceTemplate(
            "building_plan_sanction",
            "Building plan sanction",
            f"Submit architectural + structural drawings to {auth} for plan approval per local DCR.",
            "Pre-construction",
            auth,
            "high",
        ),
        ComplianceTemplate(
            "commencement_certificate",
            "Commencement Certificate (CC)",
            f"Obtain CC from {auth} after plan sanction — required before construction begins.",
            "Pre-construction",
            auth,
            "high",
        ),
    ]

    # NOCs — applicability depends on type/scale
    if project_type in ("commercial", "mixed") or inp.floors >= 4:
        items.append(
            ComplianceTemplate(
                "fire_noc",
                "Fire Department NOC",
                "Required for buildings ≥15m (≈4 floors) or commercial. Submit fire safety plan to State Fire Services.",
                "Pre-construction",
                f"{state} Fire Services Dept",
                "high",
            )
        )

    if project_type in ("commercial", "mixed"):
        items.append(
            ComplianceTemplate(
                "pollution_noc",
                "Pollution Control NOC",
                "Required for commercial/industrial projects. Submit Form 1 to State Pollution Control Board.",
                "Pre-construction",
                f"{state} Pollution Control Board",
                "medium",
            )
        )

    if inp.total_bua_sqm > 300:
        items.append(
            ComplianceTemplate(
                "tree_authority",
                "Tree Authority NOC",
                "Required if any tree-cutting / transplantation on the plot.",
                "Pre-construction",
                "Tree Authority (Forest Dept / Municipal)",
                "medium",
            )
        )

    if is_rera_applicable(inp):
        items.append(
            ComplianceTemplate(
                "rera_registration",
                "RERA registration",
                "Apply on State RERA portal before any marketing/booking. Mandatory for projects >500 sqm or 8 units.",
                "Pre-construction",
                f"{state} RERA Authority",
                "high",
            )
        )

    items += [
        ComplianceTemplate(
            "labor_license",
            "Labor license (BOCW)",
            "Building & Other Construction Workers Act — register with State Labour Dept before workers come on site.",
            "Pre-construction",
            f"{state} Labour Welfare Board",
            "medium",
        ),
        ComplianceTemplate(
            "insurance",
            "Insurance (Builder's risk + Workers' comp)",
            "Builder's risk policy for construction phase + workmen's compensation under Employee's Compensation Act.",
            "Pre-construction",
            "Insurance provider",
            "medium",
        ),
    ]

    # ===== DURING CONSTRUCTION =====
    items += [
        ComplianceTemplate(
            "plinth_inspection",
            "Plinth-level inspection",
            f"Stop work after plinth — call {auth} engineer for inspection before continuing.",
            "During construction",
            auth,
            "high",
        ),
        ComplianceTemplate(
            "structural_inspection",
            "Structural milestone inspections",
            "Independent structural consultant should certify each slab pour. Maintain quality control reports (cube tests).",
            "During construction",
            "Structural Consultant",
            "high",
        ),
        ComplianceTemplate(
            "drainage_connection",
            "Drainage connection approval",
            "Coordinate with municipal water/sewage dept for stormwater + sewer line connections.",
            "During construction",
            auth,
            "medium",
        ),
        ComplianceTemplate(
            "labor_welfare_cess",
            "Labor welfare cess (1%)",
            "Pay 1% cess on construction cost to State Labour Welfare Board (BOCW Act).",
            "During construction",
            f"{state} Labour Welfare Board",
            "medium",
        ),
    ]

    # ===== POST CONSTRUCTION =====
    items += [
        ComplianceTemplate(
            "electrical_safety",
            "Electrical safety certificate",
            "Certified electrical contractor to issue safety/installation certificate per state electrical inspectorate.",
            "Post-construction",
            f"{state} Electrical Inspectorate",
            "high",
        ),
        ComplianceTemplate(
            "lift_inspection",
            "Lift / elevator safety inspection",
            "Required only if lifts are installed. State Lift Inspector certifies.",
            "Post-construction",
            f"{state} Lift Inspectorate",
            "medium",
        ),
        ComplianceTemplate(
            "completion_certificate",
            "Completion Certificate",
            f"Apply to {auth} with as-built drawings, structural stability certificate, and NOC compliance proofs.",
            "Post-construction",
            auth,
            "high",
        ),
        ComplianceTemplate(
            "occupancy_certificate",
            "Occupancy Certificate (OC)",
            f"Final approval from {auth} that the building is fit for occupation. Required for property registration & loans.",
            "Post-construction",
            auth,
            "high",
        ),
        ComplianceTemplate(
            "water_electric_connection",
            "Permanent water & electric connections",
            "Convert temporary construction connections to permanent metered supply.",
            "Post-construction",
            f"{auth} + {state} Electricity Board",
            "medium",
        ),
        ComplianceTemplate(
            "property_tax_update",
            "Property tax update",
            f"Register completed building with {auth} for revised property tax assessment.",
            "Post-construction",
            auth,
            "medium",
        ),
    ]

    if not inp.floors or inp.floors <= 1:
        # Drop the lift inspection if low-rise
        items = [i for i in items if i.code != "lift_inspection"]

    return items
