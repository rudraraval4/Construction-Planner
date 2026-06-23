from fastapi import Depends, FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api import auth, calculations, custom_boq, planning, projects, rates
from app.config import settings
from app.core.errors import AppError, register_exception_handlers
from app.core.logging import get_logger, setup_logging
from app.core.middleware import request_context_middleware
from app.database import Base, engine, get_db

setup_logging(settings.log_level)
logger = get_logger("app.main")

# Create tables on startup in development only.
# Production manages schema with Alembic migrations: `alembic upgrade head`.
if not settings.is_production:
    Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Construction Planner API",
    description="BOQ + Costing engine for Indian construction projects",
    version="0.1.0",
)

# Request-ID + access logging (added first so it wraps everything below).
app.middleware("http")(request_context_middleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(projects.router, prefix="/projects", tags=["projects"])
app.include_router(calculations.router, prefix="/projects", tags=["calculations"])
app.include_router(rates.router, prefix="/projects", tags=["rates"])
app.include_router(planning.router, prefix="/projects", tags=["planning"])
app.include_router(custom_boq.router, prefix="/projects", tags=["custom-boq"])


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
