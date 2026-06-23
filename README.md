# Construction Planner

Web application that auto-generates pre-construction reports (BOQ + costing) for Indian construction projects from engineer inputs.

## Status

**MVP functional end-to-end.** Engineer signs up, enters project parameters through a multi-step wizard, and the app generates a Bill of Quantities, material requirements, an itemized cost estimate (with overheads, contingency and GST), a construction schedule, and a compliance checklist — viewable in the browser and exportable as PDF.

Implemented:

- **Auth** — JWT register / login / me
- **Projects** — CRUD + dashboard stats
- **Calc engine** — quantities (structural, walls, finishes), material take-off, costing
- **Rates** — resolution order: user override → city → state → pan-India default
- **Schedule** — auto-generated construction activity timeline
- **Compliance** — generated approvals/checklist, item status tracking
- **Customization** — custom BOQ line items, per-rate overrides, scenario comparison
- **Reports** — on-screen report view + PDF export (reportlab)

## Stack

- **Backend:** FastAPI, SQLAlchemy 2.0, SQLite (dev) / PostgreSQL (prod), Alembic migrations, JWT auth
- **Frontend:** React 18 + Vite + TypeScript + Tailwind + Zustand
- **Reports:** reportlab (PDF)

## Scope (MVP)

BOQ + Costing for Indian construction patterns. User inputs project parameters via the wizard; app generates Bill of Quantities, material requirements, and itemized cost estimate with GST.

Rate resolution: user override → city → pan-India default.

## Quickstart

### Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env          # then edit .env (see Configuration below)
alembic upgrade head            # create / migrate the database schema
python -m app.seed              # load construction rates into the DB
uvicorn app.main:app --reload
```
API docs: http://localhost:8000/docs

> In development (`ENVIRONMENT=development`) the app also auto-creates tables on
> startup, so `alembic upgrade head` is optional locally. In production it is
> required — auto-create is disabled. `python -m app.seed` is required once to
> populate the `rates` table (idempotent — safe to re-run).

To manage rates from the UI, promote a user to admin:
```bash
python -m app.seed --admin you@example.com
```
Admins then see a **Rates** screen at `/admin/rates` to edit rates without a deploy.

### Frontend
```bash
cd frontend
npm install
npm run dev
```
App: http://localhost:5173

## Configuration

Backend settings live in `backend/.env` (see `.env.example`):

| Variable | Notes |
|----------|-------|
| `ENVIRONMENT` | `development` or `production`. Production enforces a strong `JWT_SECRET` and disables table auto-create. |
| `DATABASE_URL` | SQLite for dev; a PostgreSQL URL for prod. |
| `JWT_SECRET` | Generate with `openssl rand -hex 32`. The app refuses to boot in production with the placeholder or a secret shorter than 32 chars. |
| `JWT_EXPIRE_MINUTES` | Token lifetime (default 7 days). |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins. |

## Database migrations

Schema is managed with Alembic (`backend/alembic/`).

```bash
cd backend
alembic upgrade head                              # apply migrations
alembic revision --autogenerate -m "describe it"  # after changing models
```

## Project Layout

```
construction-planner/
├── backend/
│   ├── app/        FastAPI app: api/, core/ (calc engine), models/, schemas/
│   └── alembic/    database migrations
├── frontend/       React + Vite + TS (wizard, dashboard, report view)
└── docs/           calculations.md, rates_methodology.md
```

## Disclaimer

All generated reports are **preliminary estimates**. Site verification, structural review by a licensed engineer, and local authority approval required before construction.
