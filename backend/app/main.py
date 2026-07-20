from fastapi import Depends, FastAPI, Response, status
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api import (
    admin,
    auth,
    calculations,
    custom_boq,
    planning,
    projects,
    rate_lookup,
    rates,
)
from app.config import settings
from app.core.errors import AppError, register_exception_handlers
from app.core.logging import get_logger, setup_logging
from app.core.middleware import CSRF_HEADER, request_context_middleware
from app.core.monitoring import init_sentry, metrics_response
from app.core.ratelimit import limiter
from app.database import Base, engine, get_db

setup_logging(settings.log_level)
logger = get_logger("app.main")
init_sentry()

# Create tables on startup in development only.
# Production manages schema with Alembic migrations: `alembic upgrade head`.
if not settings.is_production:
    Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Construction Planner API",
    description="BOQ + Costing engine for Indian construction projects",
    version="0.1.0",
)

# Rate limiting (slowapi): limiter on app.state + 429 handler.
app.state.limiter = limiter
# slowapi's handler signature is narrower than Starlette's type stub expects.
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)  # type: ignore[arg-type]

# Request-ID + access logging + CSRF (added first so it wraps everything below).
app.middleware("http")(request_context_middleware)

# Credentialed CORS: explicit origins (never "*"), explicit headers for the SPA.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", CSRF_HEADER],
    expose_headers=["X-Request-ID"],
)

register_exception_handlers(app)

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(projects.router, prefix="/projects", tags=["projects"])
app.include_router(calculations.router, prefix="/projects", tags=["calculations"])
app.include_router(rates.router, prefix="/projects", tags=["rates"])
app.include_router(rate_lookup.router, prefix="/rates", tags=["rates"])
app.include_router(planning.router, prefix="/projects", tags=["planning"])
app.include_router(custom_boq.router, prefix="/projects", tags=["custom-boq"])
app.include_router(admin.router, prefix="/admin", tags=["admin"])


@app.get("/")
def root():
    return {"name": "Construction Planner API", "version": "0.1.0", "docs": "/docs"}


@app.get("/health", tags=["ops"])
def health():
    """Liveness: process is up. Does not touch the database."""
    return {"status": "ok"}


@app.get("/ready", tags=["ops"])
def ready(db: Session = Depends(get_db)):
    """Readiness: dependencies (database) are reachable. 503 if not."""
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        logger.error("Readiness check failed: database unreachable")
        raise AppError(
            "Database unavailable",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="not_ready",
        ) from exc
    return {"status": "ready"}


@app.get("/metrics", tags=["ops"], include_in_schema=False)
def metrics():
    """Prometheus exposition endpoint."""
    if not settings.metrics_enabled:
        raise AppError("Metrics disabled", status_code=404, code="not_found")
    payload, content_type = metrics_response()
    return Response(content=payload, media_type=content_type)
