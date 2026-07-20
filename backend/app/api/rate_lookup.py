"""Project-independent rate lookups for the wizard.

Lets the UI show which local rates a city carries (vs the pan-India default)
before a project exists, so a customer can see what pricing basis applies.
"""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.core.costing.rates import RateResolver, covered_cities
from app.dependencies import get_current_user
from app.models import User

router = APIRouter()


class CityRate(BaseModel):
    code: str
    bucket: str
    description: str
    unit: str
    city_rate: float
    default_rate: float


class CityPreview(BaseModel):
    input_city: str
    matched_city: str | None
    covered: bool
    rates: list[CityRate]
    covered_cities: list[str]


@router.get("/cities", response_model=list[str])
def list_cities(current_user: User = Depends(get_current_user)):
    """All cities that have their own seed rates."""
    return covered_cities()


@router.get("/city-preview", response_model=CityPreview)
def city_preview(
    city: str = Query(..., min_length=1),
    current_user: User = Depends(get_current_user),
):
    """The city-specific rates that would apply (empty when the city isn't covered)."""
    resolver = RateResolver(city=city)
    matched = resolver.city if resolver.city_data else None
    rows = [
        CityRate(
            code=e["code"],
            bucket=e["bucket"],
            description=e["description"],
            unit=e["unit"],
            city_rate=e["effective_rate"],
            default_rate=e["default_rate"],
        )
        for e in (resolver.all_resolvable_codes() if resolver.city_data else [])
        if e["source"] == "city"
    ]
    return CityPreview(
        input_city=city,
        matched_city=matched,
        covered=bool(resolver.city_data),
        rates=rows,
        covered_cities=covered_cities(),
    )
