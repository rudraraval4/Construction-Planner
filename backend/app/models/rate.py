from datetime import datetime

from sqlalchemy import DateTime, Float, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Rate(Base):
    """A single construction rate, scoped pan-India or to a city.

    Resolution (in RateResolver): user override → city scope → pan scope.
    `scope_key` is the city name for city scope and "" for pan-India.
    """

    __tablename__ = "rates"
    __table_args__ = (UniqueConstraint("scope", "scope_key", "code", name="uq_rate_scope_code"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    scope: Mapped[str] = mapped_column(String(10), index=True)  # "pan" | "city"
    scope_key: Mapped[str] = mapped_column(String(80), default="", index=True)  # city or ""
    bucket: Mapped[str] = mapped_column(String(30))  # materials/labor/composite_per_sqft/fixed
    code: Mapped[str] = mapped_column(String(80), index=True)
    value: Mapped[float] = mapped_column(Float)
    unit: Mapped[str | None] = mapped_column(String(20), nullable=True)
    description: Mapped[str | None] = mapped_column(String(200), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
