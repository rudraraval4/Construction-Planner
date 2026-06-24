"""Seed the `rates` table from data/rates_seed.json (idempotent).

Run:  python -m app.seed              # seed rates
      python -m app.seed --admin EMAIL  # also promote a user to admin
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.costing.rates import invalidate_rate_cache
from app.database import SessionLocal
from app.models import Rate, User

DATA_FILE = Path(__file__).resolve().parent / "data" / "rates_seed.json"


def _upsert(db: Session, scope: str, scope_key: str, bucket: str, code: str, raw) -> None:
    if isinstance(raw, dict):
        value = float(raw["rate"])
        unit = raw.get("unit")
        description = raw.get("description")
    else:
        value, unit, description = float(raw), None, None

    existing = (
        db.query(Rate)
        .filter(Rate.scope == scope, Rate.scope_key == scope_key, Rate.code == code)
        .first()
    )
    if existing:
        existing.bucket = bucket
        existing.value = value
        existing.unit = unit
        existing.description = description
    else:
        db.add(
            Rate(
                scope=scope,
                scope_key=scope_key,
                bucket=bucket,
                code=code,
                value=value,
                unit=unit,
                description=description,
            )
        )


def seed_rates(db: Session, data: dict | None = None) -> int:
    """Upsert all pan-India and city rates. Returns the number of rows processed."""
    if data is None:
        with open(DATA_FILE, encoding="utf-8") as f:
            data = json.load(f)

    count = 0
    for bucket, codes in data.get("pan_india", {}).items():
        for code, raw in codes.items():
            _upsert(db, "pan", "", bucket, code, raw)
            count += 1

    for city, city_data in data.get("cities", {}).items():
        for bucket, codes in city_data.items():
            if bucket.startswith("_") or not isinstance(codes, dict):
                continue  # skip metadata like _state / _multiplier_note
            for code, raw in codes.items():
                _upsert(db, "city", city, bucket, code, raw)
                count += 1

    db.commit()
    invalidate_rate_cache()
    return count


def promote_admin(db: Session, email: str) -> bool:
    user = db.query(User).filter(User.email == email).first()
    if not user:
        return False
    user.is_admin = True
    db.commit()
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed rates and optionally promote an admin.")
    parser.add_argument("--admin", metavar="EMAIL", help="promote this user to admin")
    parser.add_argument(
        "--if-empty",
        action="store_true",
        help="only seed when the rates table is empty (safe for container startup)",
    )
    args = parser.parse_args()

    db = SessionLocal()
    try:
        if args.if_empty and db.query(Rate).count() > 0:
            print("Rates already present — skipping seed (--if-empty).")
        else:
            n = seed_rates(db)
            print(f"Seeded {n} rates.")
        if args.admin:
            ok = promote_admin(db, args.admin)
            print(f"Admin {args.admin}: {'promoted' if ok else 'NOT FOUND'}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
