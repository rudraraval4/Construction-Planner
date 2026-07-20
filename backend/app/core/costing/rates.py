"""Rate resolver: user override → city → pan-India fallback.

Rates live in the `rates` DB table. They're loaded once into the same nested
shape the resolver has always consumed and cached process-wide; admin edits call
`invalidate_rate_cache()` so the next resolution reflects the change.
"""

from __future__ import annotations

# Process-wide cache of the resolved rate tree. None = not loaded yet.
_RATE_CACHE: dict | None = None

# Alternate city spellings → the canonical seed key (compared lowercased).
CITY_ALIASES = {
    "baroda": "vadodara",
    "bombay": "mumbai",
    "bengaluru": "bangalore",
}


def _build_rate_tree_from_db() -> dict:
    """Materialize the `rates` table into {pan_india: {...}, cities: {...}}."""
    # Imported lazily to avoid a circular import at module load.
    from app.database import SessionLocal
    from app.models import Rate

    tree: dict = {
        "pan_india": {"materials": {}, "labor": {}, "composite_per_sqft": {}, "fixed": {}},
        "cities": {},
    }
    db = SessionLocal()
    try:
        for r in db.query(Rate).all():
            if r.scope == "pan":
                tree["pan_india"].setdefault(r.bucket, {})[r.code] = {
                    "rate": r.value,
                    "unit": r.unit,
                    "description": r.description,
                }
            else:  # city scope: stored as a plain value (matches legacy shape)
                city = tree["cities"].setdefault(r.scope_key, {})
                city.setdefault(r.bucket, {})[r.code] = r.value
    finally:
        db.close()
    return tree


def _load_rates() -> dict:
    global _RATE_CACHE
    if _RATE_CACHE is None:
        _RATE_CACHE = _build_rate_tree_from_db()
    return _RATE_CACHE


def invalidate_rate_cache() -> None:
    """Drop the cached rate tree so the next resolution reloads from the DB."""
    global _RATE_CACHE
    _RATE_CACHE = None


def covered_cities() -> list[str]:
    """Sorted list of cities that have their own seed rates."""
    return sorted(_load_rates()["cities"].keys())


class RateResolver:
    """Resolves item codes against city-aware seed data with fallback to pan-India.

    Priority (highest first):
        1. Per-project user override
        2. City-specific rate
        3. Pan-India default
    """

    def __init__(
        self,
        city: str | None = None,
        state: str | None = None,
        overrides: dict[str, float] | None = None,
    ):
        self.raw = _load_rates()
        self.state = state
        self.overrides = overrides or {}
        self.pan = self.raw["pan_india"]
        # Match the typed city case-insensitively and via known aliases so
        # "baroda"/"Vadodara"/"AHMEDABAD" all resolve. self.city becomes the
        # canonical key when matched (for the rate-source label), else the raw input.
        matched_key, self.city_data = self._match_city(city)
        self.city = matched_key or city
        self.used_overrides: set[str] = set()  # track which overrides were applied

    def _match_city(self, city: str | None) -> tuple[str | None, dict | None]:
        cities = self.raw["cities"]
        if not city:
            return None, None
        if city in cities:  # fast path: exact match
            return city, cities[city]
        norm = CITY_ALIASES.get(city.strip().lower(), city.strip().lower())
        for key, data in cities.items():
            if key.lower() == norm:
                return key, data
        return None, None

    def get(self, item_code: str) -> float | None:
        """Resolve a rate. User override → city → pan-India."""
        if item_code in self.overrides:
            self.used_overrides.add(item_code)
            return float(self.overrides[item_code])

        if self.city_data:
            for bucket in ("materials", "labor", "composite_per_sqft", "fixed"):
                cb = self.city_data.get(bucket, {}) if bucket in self.city_data else {}
                if item_code in cb:
                    val = cb[item_code]
                    if isinstance(val, dict):
                        return float(val["rate"])
                    return float(val)

        for bucket in ("materials", "labor", "composite_per_sqft", "fixed"):
            pb = self.pan.get(bucket, {})
            if item_code in pb:
                return float(pb[item_code]["rate"])
        return None

    def must(self, item_code: str) -> float:
        v = self.get(item_code)
        if v is None:
            raise KeyError(f"Rate not found for: {item_code}")
        return v

    def describe(self) -> str:
        suffix = f" + {len(self.used_overrides)} overrides" if self.used_overrides else ""
        if self.city_data:
            return f"city:{self.city}{suffix}"
        if self.state:
            return f"pan-india (city '{self.city}' not in DB){suffix}"
        return f"pan-india{suffix}"

    def all_resolvable_codes(self) -> list[dict]:
        """List every rate available for override, grouped by source."""
        out: list[dict] = []
        seen: set[str] = set()

        def add(bucket: str, code: str, info: dict | float, source: str):
            if code in seen:
                return
            seen.add(code)
            rate = self.get(code) or 0.0
            out.append(
                {
                    "code": code,
                    "bucket": bucket,
                    "description": (info.get("description") or code)
                    if isinstance(info, dict)
                    else code,
                    "unit": (info.get("unit") or "") if isinstance(info, dict) else "",
                    "default_rate": float(info["rate"]) if isinstance(info, dict) else float(info),
                    "effective_rate": rate,
                    "is_overridden": code in self.overrides,
                    "source": source,
                }
            )

        # Pan-India is the union of all available codes
        for bucket in ("materials", "labor", "composite_per_sqft", "fixed"):
            for code, info in self.pan.get(bucket, {}).items():
                src = (
                    "city"
                    if (self.city_data and code in self.city_data.get(bucket, {}))
                    else "pan_india"
                )
                add(bucket, code, info, src)
        return out
