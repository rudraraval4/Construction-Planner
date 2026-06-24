from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import case, func
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import get_current_user
from app.models import CostSummary, Project, ProjectSpecs, User
from app.schemas.project import ProjectCreate, ProjectOut, ProjectUpdate


class ProjectStats(BaseModel):
    total_projects: int
    calculated_count: int
    draft_count: int
    total_bua_sqft: float
    total_cost: float
    avg_cost_per_sqft: float


router = APIRouter()


def _get_owned_project(project_id: int, user: User, db: Session) -> Project:
    project = db.get(Project, project_id)
    if not project or project.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


@router.get("/stats", response_model=ProjectStats)
def get_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Single aggregate query instead of loading every project into memory.
    calc = case((Project.status == "calculated", 1), else_=0)
    calc_bua = case((Project.status == "calculated", Project.total_bua_sqft), else_=0.0)
    agg = (
        db.query(
            func.count(Project.id),
            func.coalesce(func.sum(calc), 0),
            func.coalesce(func.sum(Project.total_bua_sqft), 0.0),
            func.coalesce(func.sum(calc_bua), 0.0),
        )
        .filter(Project.user_id == current_user.id)
        .one()
    )
    total_projects, calculated, total_bua, calculated_bua = agg
    calculated = int(calculated)

    cost_total = (
        db.query(func.coalesce(func.sum(CostSummary.total_cost), 0.0))
        .join(Project, CostSummary.project_id == Project.id)
        .filter(Project.user_id == current_user.id)
        .scalar()
    ) or 0.0

    avg_cost_psf = (cost_total / calculated_bua) if calculated_bua else 0.0

    return ProjectStats(
        total_projects=total_projects,
        calculated_count=calculated,
        draft_count=total_projects - calculated,
        total_bua_sqft=round(total_bua or 0.0, 2),
        total_cost=round(cost_total, 2),
        avg_cost_per_sqft=round(avg_cost_psf, 2),
    )


@router.get("", response_model=list[ProjectOut])
def list_projects(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(Project)
        .options(joinedload(Project.specs))  # avoid N+1 when serializing specs
        .filter(Project.user_id == current_user.id)
        .order_by(Project.updated_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    data = payload.model_dump(exclude={"specs"})
    project = Project(user_id=current_user.id, **data)

    if payload.specs:
        project.specs = ProjectSpecs(**payload.specs.model_dump(exclude_none=True))

    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return _get_owned_project(project_id, current_user, db)


@router.put("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_owned_project(project_id, current_user, db)
    data = payload.model_dump(exclude={"specs"}, exclude_unset=True)
    for k, v in data.items():
        setattr(project, k, v)

    if payload.specs is not None:
        specs_data = payload.specs.model_dump(exclude_unset=True)
        if project.specs is None:
            project.specs = ProjectSpecs(**specs_data)
        else:
            for k, v in specs_data.items():
                setattr(project.specs, k, v)

    db.commit()
    db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_owned_project(project_id, current_user, db)
    db.delete(project)
    db.commit()
