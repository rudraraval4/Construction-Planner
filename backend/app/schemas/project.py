from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# "custom" unlocks a user-supplied rate instead of a preset tier rate.
QualityTier = Literal["basic", "standard", "premium", "luxury", "custom"]
ProjectType = Literal["residential", "commercial", "mixed"]


class ProjectSpecsIn(BaseModel):
    # Free-form strings: engineer may pick a known option or type "Other"
    structure_type: str | None = None
    concrete_grade: str | None = None
    steel_grade: str | None = None
    wall_material: str | None = None
    wall_thickness_external_mm: int | None = Field(None, ge=75, le=600)
    wall_thickness_internal_mm: int | None = Field(None, ge=75, le=300)
    slab_thickness_mm: int | None = Field(None, ge=100, le=300)
    floor_height_mm: int | None = Field(None, ge=2400, le=5000)
    quality_tier: QualityTier | None = None
    flooring_type: str | None = None
    door_window_type: str | None = None
    paint_type: str | None = None
    electrical_tier: QualityTier | None = None
    plumbing_tier: QualityTier | None = None

    # Advanced overrides — required only when grade/material is custom
    custom_cement_bags_per_cum: float | None = Field(None, ge=0, le=20)
    custom_blocks_per_cum: float | None = Field(None, ge=0, le=2000)
    custom_mortar_fraction: float | None = Field(None, ge=0, le=1)

    # Custom-tier rates. Used only when the matching tier is "custom".
    # Finishing allowance (₹/sqft of BUA) replaces the itemized flooring,
    # painting and joinery lines. MEP values are total ₹ for the whole project.
    custom_finishing_rate_per_sqft: float | None = Field(None, ge=0, le=100_000)
    custom_electrical_lumpsum: float | None = Field(None, ge=0, le=1_000_000_000)
    custom_plumbing_lumpsum: float | None = Field(None, ge=0, le=1_000_000_000)


class ProjectSpecsOut(ProjectSpecsIn):
    model_config = ConfigDict(from_attributes=True)


# Optional fields shared by create/update/out. `name` is added per-model so its
# required-ness differs (required on create/out, optional on update) without an
# inheritance override.
class ProjectFields(BaseModel):
    client_name: str | None = None
    city: str | None = None
    state: str | None = None
    pincode: str | None = Field(None, max_length=10)
    project_type: ProjectType | None = None
    plot_length_ft: float | None = Field(None, gt=0, le=10000)
    plot_width_ft: float | None = Field(None, gt=0, le=10000)
    plot_area_sqft: float | None = Field(None, gt=0, le=10_000_000)
    floors: int | None = Field(None, ge=1, le=50)
    bua_per_floor_sqft: float | None = Field(None, gt=0, le=10_000_000)
    total_bua_sqft: float | None = Field(None, gt=0, le=10_000_000)


class ProjectBase(ProjectFields):
    name: str = Field(min_length=1, max_length=200)


class ProjectCreate(ProjectBase):
    specs: ProjectSpecsIn | None = None


class ProjectUpdate(ProjectFields):
    name: str | None = Field(None, min_length=1, max_length=200)
    specs: ProjectSpecsIn | None = None


class ProjectOut(ProjectBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    created_at: datetime
    updated_at: datetime
    specs: ProjectSpecsOut | None = None
