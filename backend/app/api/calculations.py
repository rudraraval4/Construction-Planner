from types import SimpleNamespace
from typing import cast

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.compliance import generate_compliance
from app.core.engine import calculate
from app.core.errors import AppError, CalculationError
from app.core.inputs import build_inputs
from app.core.logging import get_logger
from app.core.pdf import generate_report_pdf
from app.core.schedule import generate_schedule
from app.database import get_db
from app.dependencies import get_current_user
from app.models import (
    BOQItem,
    ComplianceItem,
    CostSummary,
    MaterialRequirement,
    Project,
    ProjectSpecs,
    ScheduleActivity,
    User,
)
from app.schemas.report import BOQItemOut, CostSummaryOut, MaterialOut, ReportOut

SPEC_OVERRIDABLE_FIELDS = (
    "quality_tier",
    "flooring_type",
    "paint_type",
    "door_window_type",
    "electrical_tier",
    "plumbing_tier",
    "concrete_grade",
    "steel_grade",
    "wall_material",
)


class ScenarioRequest(BaseModel):
    quality_tier: str | None = None
    flooring_type: str | None = None
    paint_type: str | None = None
    door_window_type: str | None = None
    electrical_tier: str | None = None
    plumbing_tier: str | None = None
    concrete_grade: str | None = None
    steel_grade: str | None = None
    wall_material: str | None = None


router = APIRouter()
logger = get_logger("app.calculations")


def _get_owned(project_id: int, user: User, db: Session) -> Project:
    project = db.get(Project, project_id)
    if not project or project.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


@router.post("/{project_id}/calculate", response_model=ReportOut)
def run_calculation(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_owned(project_id, current_user, db)

    try:
        result = calculate(project, project.specs)
    except AppError:
        raise
    except Exception as exc:
        logger.exception("Engine failed for project %s", project_id)
        raise CalculationError(
            "Could not compute the estimate from the provided inputs. "
            "Check project specifications and try again."
        ) from exc

    # Wipe previous engine-generated results (preserve user-added custom rows)
    db.query(BOQItem).filter(
        BOQItem.project_id == project_id,
        BOQItem.is_custom == False,  # noqa: E712
    ).delete(synchronize_session=False)
    db.query(MaterialRequirement).filter(MaterialRequirement.project_id == project_id).delete()
    db.query(CostSummary).filter(CostSummary.project_id == project_id).delete()

    # Persist BOQ from engine. Custom items already exist with sequence numbers
    # we need to skip past.
    max_seq = max((r.seq for r in result.boq), default=0)
    for row in result.boq:
        db.add(
            BOQItem(
                project_id=project_id,
                sequence=row.seq,
                category=row.category,
                description=row.description,
                unit=row.unit,
                quantity=row.quantity,
                rate=row.rate,
                amount=row.amount,
                notes=row.notes,
                is_custom=False,
            )
        )

    # Push custom items to the end of the sequence so they appear after engine items
    custom_rows = (
        db.query(BOQItem)
        .filter(BOQItem.project_id == project_id, BOQItem.is_custom == True)  # noqa: E712
        .order_by(BOQItem.sequence)
        .all()
    )
    for i, c in enumerate(custom_rows):
        c.sequence = max_seq + i + 1

    # Persist materials
    for _, m in result.materials.items():
        db.add(
            MaterialRequirement(
                project_id=project_id,
                material=m["material"],
                unit=m["unit"],
                quantity=m["quantity"],
                rate=m["rate"],
                amount=m["amount"],
            )
        )

    cs = result.cost_summary
    # Add custom item totals back into the cost summary
    custom_total = sum(c.amount for c in custom_rows)
    if custom_total:
        cs["subtotal"] = round(cs["subtotal"] + custom_total, 2)
        cs["overhead_amount"] = round(cs["subtotal"] * cs["overhead_percent"] / 100, 2)
        new_pre_contingency = cs["subtotal"] + cs["overhead_amount"]
        cs["contingency_amount"] = round(new_pre_contingency * cs["contingency_percent"] / 100, 2)
        pre_tax = new_pre_contingency + cs["contingency_amount"]
        cs["gst_amount"] = round(pre_tax * cs["gst_percent"] / 100, 2)
        cs["total_cost"] = round(pre_tax + cs["gst_amount"], 2)
        bua = project.total_bua_sqft or 1.0
        cs["cost_per_sqft"] = round(cs["total_cost"] / bua, 2)
        cs["material_cost"] = round(cs["subtotal"] * 0.55, 2)
        cs["labor_cost"] = round(cs["subtotal"] * 0.35, 2)
        cs["equipment_cost"] = round(cs["subtotal"] * 0.10, 2)

    notes = None
    if cs["defaults_applied"]:
        notes = "Defaults applied: " + "; ".join(cs["defaults_applied"])
    db.add(
        CostSummary(
            project_id=project_id,
            material_cost=cs["material_cost"],
            labor_cost=cs["labor_cost"],
            equipment_cost=cs["equipment_cost"],
            subtotal=cs["subtotal"],
            overhead_percent=cs["overhead_percent"],
            overhead_amount=cs["overhead_amount"],
            contingency_percent=cs["contingency_percent"],
            contingency_amount=cs["contingency_amount"],
            gst_percent=cs["gst_percent"],
            gst_amount=cs["gst_amount"],
            total_cost=cs["total_cost"],
            cost_per_sqft=cs["cost_per_sqft"],
            rate_source=cs["rate_source"],
            notes=notes,
        )
    )

    # ----- Auto-generate schedule -----
    try:
        inp = build_inputs(project, project.specs)
        bua_sqft = project.total_bua_sqft or (1000.0 * (project.floors or 1))
        activities = generate_schedule(inp, bua_sqft)
    except Exception as exc:
        db.rollback()
        logger.exception("Schedule generation failed for project %s", project_id)
        raise CalculationError("Could not generate the construction schedule.") from exc
    db.query(ScheduleActivity).filter(ScheduleActivity.project_id == project_id).delete()
    for i, a in enumerate(activities):
        db.add(
            ScheduleActivity(
                project_id=project_id,
                sequence=i,
                key=a.key,
                name=a.name,
                phase=a.phase,
                duration_days=a.duration_days,
                start_day=a.start_day,
                end_day=a.end_day,
                predecessors=",".join(a.predecessors),
                parallel_hint=a.parallel_hint,
            )
        )

    # ----- Auto-generate compliance (preserve checked state) -----
    existing = {
        ci.code: ci.checked
        for ci in db.query(ComplianceItem).filter(ComplianceItem.project_id == project_id).all()
    }
    compl_items = generate_compliance(inp, project.project_type)
    db.query(ComplianceItem).filter(ComplianceItem.project_id == project_id).delete()
    for i, t in enumerate(compl_items):
        db.add(
            ComplianceItem(
                project_id=project_id,
                sequence=i,
                code=t.code,
                title=t.title,
                description=t.description,
                phase=t.phase,
                authority=t.authority,
                priority=t.priority,
                checked=existing.get(t.code, False),
            )
        )

    project.status = "calculated"
    try:
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.exception("Failed to persist calculation for project %s", project_id)
        raise CalculationError("Could not save the calculation result.") from exc

    return _build_report(project_id, db, defaults=cs["defaults_applied"])


@router.get("/{project_id}/report", response_model=ReportOut)
def get_report(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_owned(project_id, current_user, db)
    cs = db.query(CostSummary).filter(CostSummary.project_id == project_id).first()
    if not cs:
        raise HTTPException(
            status_code=404,
            detail="No report yet — call POST /projects/{id}/calculate first",
        )
    defaults: list[str] = []
    if cs.notes and cs.notes.startswith("Defaults applied:"):
        defaults = [s.strip() for s in cs.notes.replace("Defaults applied:", "").split(";")]
    return _build_report(project_id, db, defaults=defaults)


@router.post("/{project_id}/scenario")
def preview_scenario(
    project_id: int,
    payload: ScenarioRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Run the engine with spec overrides WITHOUT persisting. Returns full
    calculation result so the UI can diff against the live report."""
    project = _get_owned(project_id, current_user, db)

    overrides = payload.model_dump(exclude_none=True)
    if not overrides:
        raise HTTPException(status_code=400, detail="Provide at least one spec override")

    base = project.specs
    transient_attrs = {}
    for field in (
        "structure_type",
        "concrete_grade",
        "steel_grade",
        "wall_material",
        "wall_thickness_external_mm",
        "wall_thickness_internal_mm",
        "slab_thickness_mm",
        "floor_height_mm",
        "quality_tier",
        "flooring_type",
        "door_window_type",
        "paint_type",
        "electrical_tier",
        "plumbing_tier",
    ):
        transient_attrs[field] = getattr(base, field, None) if base else None
    transient_attrs.update(overrides)
    # Duck-typed stand-in for ProjectSpecs; the engine only reads attributes.
    transient_specs = SimpleNamespace(**transient_attrs)

    result = calculate(project, cast(ProjectSpecs, transient_specs))

    # Aggregate BOQ by category for the diff view
    by_category: dict[str, float] = {}
    for row in result.boq:
        by_category[row.category] = by_category.get(row.category, 0.0) + row.amount

    return {
        "cost_summary": result.cost_summary,
        "boq_by_category": [
            {"category": k, "amount": round(v, 2)}
            for k, v in sorted(by_category.items(), key=lambda x: -x[1])
        ],
        "materials": [
            {
                "material": m["material"],
                "unit": m["unit"],
                "quantity": m["quantity"],
                "amount": m["amount"],
            }
            for m in result.materials.values()
        ],
        "rate_source": result.rate_source,
        "overrides_applied": overrides,
    }


@router.get("/{project_id}/report/pdf")
def download_report_pdf(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_owned(project_id, current_user, db)
    cost = db.query(CostSummary).filter(CostSummary.project_id == project_id).first()
    if not cost:
        raise HTTPException(status_code=404, detail="No report yet — generate calculations first")
    boq = (
        db.query(BOQItem).filter(BOQItem.project_id == project_id).order_by(BOQItem.sequence).all()
    )
    materials = (
        db.query(MaterialRequirement)
        .filter(MaterialRequirement.project_id == project_id)
        .order_by(MaterialRequirement.material)
        .all()
    )
    schedule = (
        db.query(ScheduleActivity)
        .filter(ScheduleActivity.project_id == project_id)
        .order_by(ScheduleActivity.sequence)
        .all()
    )
    compliance = (
        db.query(ComplianceItem)
        .filter(ComplianceItem.project_id == project_id)
        .order_by(ComplianceItem.sequence)
        .all()
    )

    pdf_bytes = generate_report_pdf(
        project=project,
        specs=project.specs,
        user=current_user,
        cost=cost,
        boq=boq,
        materials=materials,
        schedule=schedule,
        compliance=compliance,
    )

    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in project.name)[:60]
    filename = f"{safe_name}_estimate.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _build_report(project_id: int, db: Session, defaults: list[str]) -> ReportOut:
    cs = db.query(CostSummary).filter(CostSummary.project_id == project_id).first()
    boq = (
        db.query(BOQItem).filter(BOQItem.project_id == project_id).order_by(BOQItem.sequence).all()
    )
    mats = db.query(MaterialRequirement).filter(MaterialRequirement.project_id == project_id).all()
    return ReportOut(
        project_id=project_id,
        cost_summary=CostSummaryOut.model_validate(cs),
        boq=[BOQItemOut.model_validate(b) for b in boq],
        materials=[MaterialOut.model_validate(m) for m in mats],
        defaults_applied=defaults,
    )
