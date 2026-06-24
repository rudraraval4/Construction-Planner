#!/bin/sh
# Apply migrations, seed rates on first boot, then start the API.
set -e

echo "Running database migrations..."
alembic upgrade head

echo "Seeding rates (only if the table is empty)..."
python -m app.seed --if-empty

echo "Starting API (workers=${WEB_CONCURRENCY:-2})..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers "${WEB_CONCURRENCY:-2}"
