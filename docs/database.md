# Database Guide

## TL;DR — No Installation Required

The app uses **SQLite**, which is built into Python. No PostgreSQL/MySQL/anything to install.

**Where the data lives:** `backend/construction_planner.db` — a single file. Delete it, you lose everything. Back it up, you're safe.

## How It Works

- SQLAlchemy ORM maps Python models to SQL tables.
- Tables auto-create on backend startup via `Base.metadata.create_all(bind=engine)` in `app/main.py`.
- The file is **created the first time** the backend starts. Subsequent restarts reuse the existing file — your users, projects, reports, and overrides persist.

## Schema Overview

```
┌─────────────────────┐
│ users               │
│  id, email,         │
│  password_hash      │
│  name, organization │
└──────────┬──────────┘
           │ 1:N
           ▼
┌─────────────────────┐       ┌──────────────────────┐
│ projects            │ 1:1   │ project_specs        │
│  id, user_id,       │◄──────┤  structure_type,     │
│  name, city, state, │       │  concrete_grade,     │
│  floors, BUA,       │       │  wall_material,      │
│  rate_overrides     │       │  quality_tier, …     │
└──────┬──┬──┬──┬─────┘       └──────────────────────┘
       │  │  │  │ 1:N
       ▼  ▼  ▼  ▼
┌──────────┐ ┌──────────────┐ ┌───────────────────┐ ┌─────────────────┐
│ boq_items│ │ material_    │ │ schedule_         │ │ compliance_     │
│  ...     │ │  requirements│ │   activities      │ │   items         │
│  is_     │ │  ...         │ │  ...              │ │  ...            │
│  custom  │ │              │ │                   │ │  checked        │
└──────────┘ └──────────────┘ └───────────────────┘ └─────────────────┘
                                                     ┌────────────────┐
                                                     │ cost_summary   │
                                                     │  (1:1 project) │
                                                     └────────────────┘
```

## Tables

| Table | Purpose | Cascade on project delete |
|-------|---------|---------------------------|
| `users` | Accounts (email + bcrypt hash) | N/A |
| `projects` | Project header, location, geometry, **rate_overrides JSON** | — |
| `project_specs` | 1:1 with project — structure, finishes, MEP choices | ✓ |
| `boq_items` | Engine-generated + custom BOQ rows (`is_custom` flag) | ✓ |
| `material_requirements` | Aggregated material list (cement bags, steel kg, …) | ✓ |
| `cost_summary` | 1:1 — totals, overhead, GST, rate source | ✓ |
| `schedule_activities` | Gantt activities with start/end days | ✓ |
| `compliance_items` | Checklist items with `checked` boolean | ✓ |

## Data Lifecycle

| Action | DB effect |
|--------|-----------|
| Register user | Row in `users` |
| Create project | Row in `projects` + optional `project_specs` |
| Edit project | Updates `projects` + `project_specs`; **stored report becomes stale** (UI shows banner) |
| Calculate report | Wipes engine BOQ items (keeps custom ones), regenerates materials/cost/schedule/compliance |
| Set rate overrides | JSON updated in `projects.rate_overrides`; takes effect on next calculate |
| Add custom BOQ item | Row added to `boq_items` with `is_custom=true`; survives recalculation |
| Toggle compliance | Updates `compliance_items.checked` |
| Delete project | All child rows cascade-deleted automatically |

## Backup

The whole database is one file:

```powershell
# Back up
copy backend\construction_planner.db backend\construction_planner.db.bak

# Restore
copy backend\construction_planner.db.bak backend\construction_planner.db
```

## Inspect Manually

Any SQLite browser works. Recommended: [DB Browser for SQLite](https://sqlitebrowser.org/) (free, GUI).

Or use Python from the project venv:

```powershell
cd backend
.venv\Scripts\activate
python
```

```python
from app.database import SessionLocal
from app.models import User, Project
db = SessionLocal()
db.query(User).all()
db.query(Project).all()
```

## Schema Changes (Dev Only)

Currently we don't use migrations (Alembic). When a model changes:

- **If you have no important data**: delete `construction_planner.db`, restart backend, the new schema rebuilds.
- **If you have data to preserve**: we'll add Alembic migrations before production. For now, manually `ALTER TABLE` via a SQLite browser, or export → reset → re-import.

## Moving to PostgreSQL (Future)

When ready for production, swap to PostgreSQL by changing `DATABASE_URL` in `backend/.env`:

```env
# Dev (current)
DATABASE_URL=sqlite:///./construction_planner.db

# Prod (future)
DATABASE_URL=postgresql+psycopg2://user:pass@host:5432/construction_planner
```

Install PostgreSQL only when you're ready to deploy. For now, SQLite is perfect for development and even small production deployments.

## FAQ

**Q: I restart the backend and my account is gone — why?**
A: Earlier sprints deleted the DB file on restart because the schema was changing. As of Sprint 6, the file is **preserved**. If you lose data again, check whether `backend\construction_planner.db` still exists.

**Q: Where's the database file?**
A: `backend\construction_planner.db` (relative to project root).

**Q: How do I reset everything to a clean state?**
A: Stop the backend, delete `construction_planner.db`, restart. Tables rebuild from `Base.metadata.create_all()`.

**Q: Can multiple users see each other's projects?**
A: No — every endpoint filters by `user_id == current_user.id`. Each user's projects are isolated.
