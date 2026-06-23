"""Rate resolver: user override → city → state → pan-India fallback."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent.parent / "data" / "rates_seed.json"


@lru_cache(maxsize=1)
def _load_rates() -> dict:
    with open(DATA_FILE, encoding="utf-8") as f:
        return json.load(f)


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
        self.city = city
        self.state = state
        self.overrides = overrides or {}
        self.pan = self.raw["pan_india"]
        self.city_data = self.raw["cities"].get(city or "", None) if city else None
        self.used_overrides: set[str] = set()  # track which overrides were applied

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
                    "description": info.get("description", code)
                    if isinstance(info, dict)
                    else code,
                    "unit": info.get("unit", "") if isinstance(info, dict) else "",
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
