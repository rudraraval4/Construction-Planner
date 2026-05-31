from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.compliance import generate_compliance
from app.core.inputs import build_inputs
from app.core.schedule import generate_schedule, schedule_summary
from app.database import get_db
from app.dependencies import get_current_user
from app.models import ComplianceItem, Project, ScheduleActivity, User
from app.schemas.planning import (
    ComplianceItemOut,
    ComplianceOut,
    ScheduleActivityOut,
    ScheduleOut,
    ToggleChecked,
)

router = APIRouter()


def _get_owned(project_id: int, user: User, db: Session) -> Project:
    project = db.get(Project, project_id)
    if not project or project.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


# ===== Schedule =====

@router.post("/{project_id}/schedule/generate", response_model=ScheduleOut)
def generate_schedule_endpoint(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_owned(project_id, current_user, db)
    inp = build_inputs(project, project.specs)
    bua_sqft = (project.total_bua_sqft or 1000.0 * (project.floors or 1))

    activities = generate_schedule(inp, bua_sqft)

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
    db.commit()

    return _build_schedule_out(project_id, db)


@router.get("/{project_id}/schedule", response_model=ScheduleOut)
def get_schedule(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_owned(project_id, current_user, db)
    rows = (
        db.query(ScheduleActivity)
        .filter(ScheduleActivity.project_id == project_id)
        .order_by(ScheduleActivity.sequence)
        .all()
    )
    if not rows:
        raise HTTPException(
            status_code=404,
            detail="No schedule yet — call POST /projects/{id}/schedule/generate first",
        )
    return _build_schedule_out(project_id, db)


def _build_schedule_out(project_id: int, db: Session) -> ScheduleOut:
    rows = (
        db.query(ScheduleActivity)
        .filter(ScheduleActivity.project_id == project_id)
        .order_by(ScheduleActivity.sequence)
        .all()
    )
    total_days = max((r.end_day for r in rows), default=0)
    phases = sorted({r.phase for r in rows})
    return ScheduleOut(
        project_id=project_id,
        total_days=total_days,
        total_months=round(total_days / 30.0, 1),
        activity_count=len(rows),
        phases=phases,
        activities=[ScheduleActivityOut.model_validate(r) for r in rows],
    )


# ===== Compliance =====

@router.post("/{project_id}/compliance/generate", response_model=ComplianceOut)
def generate_compliance_endpoint(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_owned(project_id, current_user, db)
    inp = build_inputs(project, project.specs)

    # Preserve existing checked states (keyed by code)
    existing = {
        ci.code: ci.checked
        for ci in db.query(ComplianceItem).filter(ComplianceItem.project_id == project_id).all()
    }

    items = generate_compliance(inp, project.project_type)

    db.query(ComplianceItem).filter(ComplianceItem.project_id == project_id).delete()
    for i, t in enumerate(items):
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
    db.commit()

    return _build_compliance_out(project_id, db)


@router.get("/{project_id}/compliance", response_model=ComplianceOut)
def get_compliance(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_owned(project_id, current_user, db)
    rows = (
        db.query(ComplianceItem)
        .filter(ComplianceItem.project_id == project_id)
        .order_by(ComplianceItem.sequence)
        .all()
    )
    if not rows:
        raise HTTPException(
            status_code=404,
            detail="No checklist yet — call POST /projects/{id}/compliance/generate first",
        )
    return _build_compliance_out(project_id, db)


@router.patch("/{project_id}/compliance/{item_id}", response_model=ComplianceItemOut)
def toggle_compliance(
    project_id: int,
    item_id: int,
    payload: ToggleChecked,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_owned(project_id, current_user, db)
    item = db.get(ComplianceItem, item_id)
    if not item or item.project_id != project_id:
        raise HTTPException(status_code=404, detail="Compliance item not found")
    item.checked = payload.checked
    db.commit()
    db.refresh(item)
    return ComplianceItemOut.model_validate(item)


def _build_compliance_out(project_id: int, db: Session) -> ComplianceOut:
    rows = (
        db.query(ComplianceItem)
        .filter(ComplianceItem.project_id == project_id)
        .order_by(ComplianceItem.sequence)
        .all()
    )
    return ComplianceOut(
        project_id=project_id,
        total_items=len(rows),
        checked_items=sum(1 for r in rows if r.checked),
        items=[ComplianceItemOut.model_validate(r) for r in rows],
    )
