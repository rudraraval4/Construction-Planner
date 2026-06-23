from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, calculations, custom_boq, planning, projects, rates
from app.config import settings
from app.database import Base, engine

# Create tables on startup in development only.
# Production manages schema with Alembic migrations: `alembic upgrade head`.
if not settings.is_production:
    Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Construction Planner API",
    description="BOQ + Costing engine for Indian construction projects",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(projects.router, prefix="/projects", tags=["projects"])
app.include_router(calculations.router, prefix="/projects", tags=["calculations"])
app.include_router(rates.router, prefix="/projects", tags=["rates"])
app.include_router(planning.router, prefix="/projects", tags=["planning"])
app.include_router(custom_boq.router, prefix="/projects", tags=["custom-boq"])


@app.get("/")
def root():
    return {"name": "Construction Planner API", "version": "0.1.0", "docs": "/docs"}


@app.get("/health")
def health():
    return {"status": "ok"}
