from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Scope = Literal["pan", "city"]
Bucket = Literal["materials", "labor", "composite_per_sqft", "fixed"]


class RateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    scope: str
    scope_key: str
    bucket: str
    code: str
    value: float
    unit: str | None = None
    description: str | None = None
    updated_at: datetime


class RateCreate(BaseModel):
    scope: Scope
    scope_key: str = ""  # city name for city scope; "" for pan
    bucket: Bucket
    code: str = Field(min_length=1, max_length=80)
    value: float = Field(ge=0)
    unit: str | None = None
    description: str | None = None


class RateUpdate(BaseModel):
    value: float | None = Field(None, ge=0)
    unit: str | None = None
    description: str | None = None
    bucket: Bucket | None = None
