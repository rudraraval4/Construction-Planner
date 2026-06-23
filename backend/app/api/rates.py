import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.costing.rates import RateResolver
from app.database import get_db
from app.dependencies import get_current_user
from app.models import Project, User

router = APIRouter()


class RateEntry(BaseModel):
    code: str
    bucket: str
    description: str
    unit: str
    default_rate: float
    effective_rate: float
    is_overridden: bool
    source: str


class RateOverrides(BaseModel):
    overrides: dict[str, float] = Field(default_factory=dict)


def _get_owned(project_id: int, user: User, db: Session) -> Project:
    project = db.get(Project, project_id)
    if not project or project.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


@router.get("/{project_id}/rates", response_model=list[RateEntry])
def list_rates(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return every resolvable rate with the value that would be used for this project."""
    project = _get_owned(project_id, current_user, db)
    try:
        overrides: dict[str, Any] = json.loads(project.rate_overrides or "{}")
    except (ValueError, TypeError):
        overrides = {}
    resolver = RateResolver(city=project.city, state=project.state, overrides=overrides)
    return resolver.all_resolvable_codes()


@router.get("/{project_id}/rate-overrides", response_model=RateOverrides)
def get_overrides(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_owned(project_id, current_user, db)
    try:
        overrides = json.loads(project.rate_overrides or "{}")
    except (ValueError, TypeError):
        overrides = {}
    return RateOverrides(overrides=overrides)


@router.put("/{project_id}/rate-overrides", response_model=RateOverrides)
def set_overrides(
    project_id: int,
    payload: RateOverrides,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _get_owned(project_id, current_user, db)
    # Strip out blank/zero overrides; user clearing a field removes the override
    clean = {
        k: float(v) for k, v in payload.overrides.items() if v not in (None, "") and float(v) > 0
    }
    project.rate_overrides = json.dumps(clean)
    db.commit()
    return RateOverrides(overrides=clean)
