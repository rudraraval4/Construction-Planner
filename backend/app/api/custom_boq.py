"""Endpoints for engineer-added custom BOQ items (not produced by the engine)."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import BOQItem, Project, User
from app.schemas.report import BOQItemOut

router = APIRouter()


class CustomBOQItemIn(BaseModel):
    category: str = Field(min_length=1, max_length=60)
    description: str = Field(min_length=1, max_length=300)
    unit: str = Field(min_length=1, max_length=20)
    quantity: float = Field(gt=0)
    rate: float = Field(ge=0)
    notes: str | None = None


class CustomBOQItemOut(BOQItemOut):
    model_config = ConfigDict(from_attributes=True)
    id: int
    is_custom: bool = True


def _get_owned(project_id: int, user: User, db: Session) -> Project:
    project = db.get(Project, project_id)
    if not project or project.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


@router.get("/{project_id}/boq/custom", response_model=list[CustomBOQItemOut])
def list_custom(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_owned(project_id, current_user, db)
    rows = (
        db.query(BOQItem)
        .filter(BOQItem.project_id == project_id, BOQItem.is_custom == True)  # noqa: E712
        .order_by(BOQItem.sequence)
        .all()
    )
    return [CustomBOQItemOut.model_validate(r) for r in rows]


@router.post("/{project_id}/boq/custom", response_model=CustomBOQItemOut, status_code=status.HTTP_201_CREATED)
def add_custom(
    project_id: int,
    payload: CustomBOQItemIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_owned(project_id, current_user, db)
    max_seq = (
        db.query(BOQItem).filter(BOQItem.project_id == project_id).count() + 1
    )
    item = BOQItem(
        project_id=project_id,
        sequence=max_seq * 1000,  # custom items sort after engine items
        category=payload.category,
        description=payload.description,
        unit=payload.unit,
        quantity=payload.quantity,
        rate=payload.rate,
        amount=round(payload.quantity * payload.rate, 2),
        notes=payload.notes,
        is_custom=True,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return CustomBOQItemOut.model_validate(item)


@router.patch("/{project_id}/boq/custom/{item_id}", response_model=CustomBOQItemOut)
def update_custom(
    project_id: int,
    item_id: int,
    payload: CustomBOQItemIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_owned(project_id, current_user, db)
    item = db.get(BOQItem, item_id)
    if not item or item.project_id != project_id or not item.is_custom:
        raise HTTPException(status_code=404, detail="Custom item not found")
    item.category = payload.category
    item.description = payload.description
    item.unit = payload.unit
    item.quantity = payload.quantity
    item.rate = payload.rate
    item.amount = round(payload.quantity * payload.rate, 2)
    item.notes = payload.notes
    db.commit()
    db.refresh(item)
    return CustomBOQItemOut.model_validate(item)


@router.delete("/{project_id}/boq/custom/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_custom(
    project_id: int,
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_owned(project_id, current_user, db)
    item = db.get(BOQItem, item_id)
    if not item or item.project_id != project_id or not item.is_custom:
        raise HTTPException(status_code=404, detail="Custom item not found")
    db.delete(item)
    db.commit()
