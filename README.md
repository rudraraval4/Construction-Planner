# Construction Planner

Web application that auto-generates pre-construction reports (BOQ + costing) for Indian construction projects from engineer inputs.

## Status

**Sprint 1** — Foundation: backend scaffold, auth, project CRUD, frontend scaffold, login/dashboard.

## Stack

- **Backend:** FastAPI, SQLAlchemy 2.0, SQLite (dev) / PostgreSQL (prod), JWT auth
- **Frontend:** React 18 + Vite + TypeScript + Tailwind + shadcn/ui + Zustand + React Query
- **Reports (later):** WeasyPrint (PDF), openpyxl (Excel)

## Scope (MVP)

BOQ + Costing for Indian construction patterns. User inputs project parameters via 5-step wizard; app generates Bill of Quantities, material requirements, and itemized cost estimate with GST.

Rate resolution: user override → city → state → pan-India default.

## Quickstart

### Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload
```
API docs: http://localhost:8000/docs

### Frontend
```bash
cd frontend
npm install
npm run dev
```
App: http://localhost:5173

## Project Layout

```
construction-planner/
├── backend/    FastAPI + SQLAlchemy + calc engine (later sprints)
├── frontend/   React + Vite + TS
└── docs/       calculations.md, rates_methodology.md
```

## Disclaimer

All generated reports are **preliminary estimates**. Site verification, structural review by a licensed engineer, and local authority approval required before construction.
