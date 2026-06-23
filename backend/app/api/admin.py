"""Admin-only rate management. All routes require an admin user.

Every mutation invalidates the rate cache so the engine picks up changes on the
next calculation without a restart.
"""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.costing.rates import invalidate_rate_cache
from app.core.errors import ConflictError, NotFoundError
from app.database import get_db
from app.dependencies import require_admin
from app.models import Rate, User
from app.schemas.rate import RateCreate, RateOut, RateUpdate

router = APIRouter()


@router.get("/rates", response_model=list[RateOut])
def list_rates(
    scope: str | None = Query(None),
    scope_key: str | None = Query(None),
    bucket: str | None = Query(None),
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    q = db.query(Rate)
    if scope:
        q = q.filter(Rate.scope == scope)
    if scope_key is not None:
        q = q.filter(Rate.scope_key == scope_key)
    if bucket:
        q = q.filter(Rate.bucket == bucket)
    return q.order_by(Rate.scope, Rate.scope_key, Rate.code).offset(offset).limit(limit).all()


@router.post("/rates", response_model=RateOut, status_code=status.HTTP_201_CREATED)
def create_rate(
    payload: RateCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    scope_key = "" if payload.scope == "pan" else payload.scope_key
    existing = (
        db.query(Rate)
        .filter(Rate.scope == payload.scope, Rate.scope_key == scope_key, Rate.code == payload.code)
        .first()
    )
    if existing:
        raise ConflictError(
            f"Rate already exists for {payload.scope}/{scope_key or '*'}/{payload.code}"
        )

    rate = Rate(
        scope=payload.scope,
        scope_key=scope_key,
        bucket=payload.bucket,
        code=payload.code,
        value=payload.value,
        unit=payload.unit,
        description=payload.description,
    )
    db.add(rate)
    db.commit()
    db.refresh(rate)
    invalidate_rate_cache()
    return rate


@router.patch("/rates/{rate_id}", response_model=RateOut)
def update_rate(
    rate_id: int,
    payload: RateUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    rate = db.get(Rate, rate_id)
    if not rate:
        raise NotFoundError("Rate not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(rate, field, value)
    db.commit()
    db.refresh(rate)
    invalidate_rate_cache()
    return rate


@router.delete("/rates/{rate_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rate(
    rate_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    rate = db.get(Rate, rate_id)
    if not rate:
        raise NotFoundError("Rate not found")
    db.delete(rate)
    db.commit()
    invalidate_rate_cache()
