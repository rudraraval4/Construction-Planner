from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)

    name: Mapped[str] = mapped_column(String(200))
    client_name: Mapped[str | None] = mapped_column(String(200), nullable=True)

    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    pincode: Mapped[str | None] = mapped_column(String(10), nullable=True)

    project_type: Mapped[str | None] = mapped_column(
        String(40), nullable=True
    )  # residential/commercial/mixed

    plot_length_ft: Mapped[float | None] = mapped_column(Float, nullable=True)
    plot_width_ft: Mapped[float | None] = mapped_column(Float, nullable=True)
    plot_area_sqft: Mapped[float | None] = mapped_column(Float, nullable=True)

    floors: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )  # G + X (stored as total floors)
    bua_per_floor_sqft: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_bua_sqft: Mapped[float | None] = mapped_column(Float, nullable=True)

    status: Mapped[str] = mapped_column(String(20), default="draft")  # draft/calculated/finalized

    # JSON string: {rate_code: custom_value}. Empty when no overrides.
    rate_overrides: Mapped[str] = mapped_column(Text, default="{}")

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    owner: Mapped["User"] = relationship(back_populates="projects")
    specs: Mapped["ProjectSpecs | None"] = relationship(
        back_populates="project", uselist=False, cascade="all, delete-orphan"
    )


class ProjectSpecs(Base):
    __tablename__ = "project_specs"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), unique=True, index=True
    )

    structure_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    concrete_grade: Mapped[str | None] = mapped_column(String(10), nullable=True)
    steel_grade: Mapped[str | None] = mapped_column(String(10), nullable=True)
    wall_material: Mapped[str | None] = mapped_column(String(40), nullable=True)
    wall_thickness_external_mm: Mapped[int | None] = mapped_column(Integer, nullable=True)
    wall_thickness_internal_mm: Mapped[int | None] = mapped_column(Integer, nullable=True)
    slab_thickness_mm: Mapped[int | None] = mapped_column(Integer, nullable=True)
    floor_height_mm: Mapped[int | None] = mapped_column(Integer, nullable=True)

    quality_tier: Mapped[str | None] = mapped_column(String(20), nullable=True)
    flooring_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    door_window_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    paint_type: Mapped[str | None] = mapped_column(String(40), nullable=True)

    electrical_tier: Mapped[str | None] = mapped_column(String(20), nullable=True)
    plumbing_tier: Mapped[str | None] = mapped_column(String(20), nullable=True)

    # Advanced overrides — only used when concrete_grade / wall_material are custom ("Other")
    custom_cement_bags_per_cum: Mapped[float | None] = mapped_column(Float, nullable=True)
    custom_blocks_per_cum: Mapped[float | None] = mapped_column(Float, nullable=True)
    custom_mortar_fraction: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Custom-tier rates — only used when the matching tier is "custom".
    # Finishing allowance is ₹/sqft of BUA; MEP values are total ₹ for the project.
    custom_finishing_rate_per_sqft: Mapped[float | None] = mapped_column(Float, nullable=True)
    custom_electrical_lumpsum: Mapped[float | None] = mapped_column(Float, nullable=True)
    custom_plumbing_lumpsum: Mapped[float | None] = mapped_column(Float, nullable=True)

    project: Mapped["Project"] = relationship(back_populates="specs")
