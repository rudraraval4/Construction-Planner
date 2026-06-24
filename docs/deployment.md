# Deployment & Operations Runbook

Operational guide for running Construction Planner in production.

## Architecture

```
Browser ──▶ web (nginx, static SPA)         :8080
        ──▶ api (FastAPI/uvicorn)           :8000 ──▶ db (PostgreSQL) :5432
```

- **web** — built static assets served by nginx (SPA fallback). `VITE_*` values
  are inlined at build time.
- **api** — stateless FastAPI app; scale horizontally behind a load balancer.
- **db** — PostgreSQL; the only stateful component (back it up).

## Prerequisites

- Docker + Docker Compose (or any container runtime / managed equivalents).
- A TLS-terminating proxy in front of the app in production. Auth cookies are
  `Secure` when `ENVIRONMENT=production`, so the public origin **must be HTTPS**
  (localhost is exempt as a secure context).

## Configuration

Secrets and config come from environment variables (never commit real values).

| Variable | Required | Notes |
|----------|----------|-------|
| `ENVIRONMENT` | yes | `production` enforces secret strength + disables table auto-create. |
| `JWT_SECRET` | yes | `openssl rand -hex 32`. Rotating it invalidates all sessions. |
| `DATABASE_URL` | yes | `postgresql+psycopg://user:pass@host:5432/db` |
| `CORS_ORIGINS` | yes | Comma-separated public frontend origins (exact scheme+host+port). |
| `ACCESS_TOKEN_EXPIRE_MINUTES` / `REFRESH_TOKEN_EXPIRE_DAYS` | no | Defaults 15 / 7. |
| `COOKIE_DOMAIN` | no | Set when API and SPA share a parent domain (e.g. `.example.com`). |
| `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` | no | Per-process pool (defaults 5 / 10). |
| `WEB_CONCURRENCY` | no | uvicorn worker processes per api container (default 2). |
| `SENTRY_DSN` | no | Backend error tracking; blank disables. |
| `VITE_API_URL` / `VITE_SENTRY_DSN` | build-time | Frontend API base + Sentry DSN. |
| `METRICS_ENABLED` | no | Exposes `/metrics` (default true). |

## Deploy (Docker Compose)

```bash
cp .env.docker.example .env
#   set JWT_SECRET, POSTGRES_PASSWORD, CORS_ORIGINS, VITE_API_URL for your host
docker compose up --build -d
docker compose logs -f api   # watch migrations + startup
```

On start the api container runs `alembic upgrade head` and seeds rates **only if
the table is empty** (admin-edited rates are preserved across restarts).

### Promote an admin

```bash
docker compose exec api python -m app.seed --admin you@example.com
```

### Updating rates from the JSON source (overwrites edited values)

```bash
docker compose exec api python -m app.seed
```

## Database migrations

Schema changes ship as Alembic revisions and are applied automatically on api
start. To run manually:

```bash
docker compose exec api alembic upgrade head
docker compose exec api alembic downgrade -1   # roll back one revision
```

## Backups & restore (PostgreSQL)

```bash
# Backup (schedule this, e.g. nightly cron)
docker compose exec -T db pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" | gzip > backup-$(date +%F).sql.gz

# Restore into a fresh database
gunzip -c backup-YYYY-MM-DD.sql.gz | docker compose exec -T db psql -U "$POSTGRES_USER" "$POSTGRES_DB"
```

The `pgdata` named volume holds the database files — include it in
volume-level snapshots if your platform supports them.

## Scaling

- **API**: stateless — run multiple replicas and/or raise `WEB_CONCURRENCY`.
  Sessions are JWT cookies (no server affinity needed); refresh tokens live in
  the shared DB.
- **DB**: vertical scaling first; tune `DB_POOL_SIZE` so
  `replicas × workers × pool_size` stays under the server's `max_connections`.

## Observability & health

| Endpoint | Purpose |
|----------|---------|
| `GET /health` | Liveness (no DB). Wire to the container/orchestrator liveness probe. |
| `GET /ready` | Readiness (pings DB, 503 if down). Use for the readiness probe / LB. |
| `GET /metrics` | Prometheus request counts + latency histograms. |

- Logs are structured JSON with a `request_id`; the same ID is returned in the
  `X-Request-ID` response header for end-to-end tracing.
- Set `SENTRY_DSN` (and `VITE_SENTRY_DSN` at build) to capture exceptions.

## Rollback

```bash
# Redeploy a previous image/commit
git checkout <previous-sha>
docker compose up --build -d
# If a migration must be undone:
docker compose exec api alembic downgrade <revision>
```

## Production security checklist

- [ ] `ENVIRONMENT=production` and a strong unique `JWT_SECRET`.
- [ ] HTTPS at the edge (required for `Secure` cookies off localhost).
- [ ] `CORS_ORIGINS` lists only your real frontend origin(s).
- [ ] Strong `POSTGRES_PASSWORD`; DB not exposed publicly.
- [ ] Backups scheduled and a restore tested.
- [ ] `SENTRY_DSN` configured; `/health` + `/ready` wired to probes.
