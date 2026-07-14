# Deployment & Operations Runbook

Operational guide for running Construction Planner in production, hosted directly
(no containers).

## Architecture

```
Browser ──▶ reverse proxy (nginx/Caddy, TLS)
              ├──▶ static SPA  (frontend/dist, served as files)
              └──▶ /api  ──▶ FastAPI (gunicorn + uvicorn workers) :8000 ──▶ PostgreSQL :5432
```

- **frontend** — static assets built with `npm run build`; served by the reverse
  proxy (or any static host / CDN). `VITE_*` values are inlined at build time.
- **backend** — stateless FastAPI app run under gunicorn with uvicorn workers;
  scale by adding processes/hosts behind the proxy.
- **db** — PostgreSQL; the only stateful component (back it up).

## Prerequisites

- **Server**: Python 3.12, PostgreSQL 14+, and a reverse proxy (nginx or Caddy).
- **Build machine** (can be the same box or CI): Node 20 to build the frontend.
- **TLS** at the proxy. Auth cookies are `Secure` when `ENVIRONMENT=production`, so
  the public origin **must be HTTPS** (localhost is exempt as a secure context).

## Configuration

Backend config comes from environment variables (`backend/.env` or the service
environment). Never commit real values.

| Variable | Required | Notes |
|----------|----------|-------|
| `ENVIRONMENT` | yes | `production` enforces secret strength + disables table auto-create. |
| `JWT_SECRET` | yes | `openssl rand -hex 32`. Rotating it invalidates all sessions. |
| `DATABASE_URL` | yes | `postgresql+psycopg://user:pass@host:5432/db` |
| `CORS_ORIGINS` | yes | Comma-separated public frontend origins (exact scheme+host+port). |
| `ACCESS_TOKEN_EXPIRE_MINUTES` / `REFRESH_TOKEN_EXPIRE_DAYS` | no | Defaults 15 / 7. |
| `COOKIE_DOMAIN` | no | Set when API and SPA share a parent domain (e.g. `.example.com`). |
| `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` | no | Per-process pool (defaults 5 / 10). |
| `SENTRY_DSN` | no | Backend error tracking; blank disables. |
| `METRICS_ENABLED` | no | Exposes `/metrics` (default true). |

Frontend build-time variables (inlined into the bundle by Vite):

| Variable | Notes |
|----------|-------|
| `VITE_API_URL` | Public backend base URL the SPA calls (e.g. `https://api.example.com`). |
| `VITE_SENTRY_DSN` | Optional frontend error tracking. |

## Deploy — backend

```bash
cd backend
python -m venv .venv && . .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt gunicorn
cp .env.example .env                             # then edit for production
alembic upgrade head                             # apply migrations
python -m app.seed --if-empty                    # seed rates only if table empty
# Run under gunicorn with uvicorn workers (tune -w to CPU cores):
gunicorn app.main:app -k uvicorn.workers.UvicornWorker -w 4 -b 127.0.0.1:8000
```

Run gunicorn under a process manager so it restarts on boot/crash. Example
systemd unit (`/etc/systemd/system/construction-api.service`):

```ini
[Unit]
Description=Construction Planner API
After=network.target postgresql.service

[Service]
WorkingDirectory=/srv/construction-planner/backend
EnvironmentFile=/srv/construction-planner/backend/.env
ExecStart=/srv/construction-planner/backend/.venv/bin/gunicorn app.main:app \
  -k uvicorn.workers.UvicornWorker -w 4 -b 127.0.0.1:8000
Restart=always
User=www-data

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable --now construction-api
```

## Deploy — frontend

```bash
cd frontend
npm ci
VITE_API_URL=https://api.example.com npm run build   # outputs to frontend/dist
# copy dist/ to the web root the proxy serves, e.g.:
rsync -a --delete dist/ /var/www/construction-planner/
```

### Reverse proxy (nginx example)

```nginx
server {
    listen 443 ssl;
    server_name app.example.com;
    # ssl_certificate / ssl_certificate_key ...

    root /var/www/construction-planner;
    index index.html;

    # SPA client-side routing
    location / {
        try_files $uri $uri/ /index.html;
    }

    # Proxy API calls to the backend (adjust if the SPA calls a separate host)
    location /api/ {
        proxy_pass http://127.0.0.1:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

> If the SPA and API are on **separate** hostnames, point `VITE_API_URL` at the
> API host and add that host to `CORS_ORIGINS`; the `/api/` proxy block is then
> unnecessary.

## Database migrations

Schema changes ship as Alembic revisions. Apply on each deploy **before**
restarting the API:

```bash
cd backend && . .venv/bin/activate
alembic upgrade head
alembic downgrade -1   # roll back one revision if needed
```

## Rate data

```bash
python -m app.seed --admin you@example.com   # promote a user to admin
python -m app.seed                           # reload rates from JSON (overwrites edits)
```

Admins can also edit rates in-app at `/admin/rates` without a deploy.

## Backups & restore (PostgreSQL)

```bash
# Backup (schedule nightly via cron)
pg_dump "$DATABASE_URL" | gzip > backup-$(date +%F).sql.gz

# Restore into a fresh database
gunzip -c backup-YYYY-MM-DD.sql.gz | psql "$DATABASE_URL"
```

## Scaling

- **API**: stateless — run more gunicorn workers (`-w`) and/or more hosts behind
  the proxy. Sessions are JWT cookies (no server affinity); refresh tokens live in
  the shared DB.
- **DB**: vertical scaling first; keep `hosts × workers × DB_POOL_SIZE` under the
  server's `max_connections`.

## Observability & health

| Endpoint | Purpose |
|----------|---------|
| `GET /health` | Liveness (no DB). Wire to your process-manager/uptime check. |
| `GET /ready` | Readiness (pings DB, 503 if down). Use for load-balancer health checks. |
| `GET /metrics` | Prometheus request counts + latency histograms. |

- Logs are structured JSON with a `request_id`; the same ID is returned in the
  `X-Request-ID` response header for end-to-end tracing.
- Set `SENTRY_DSN` (and `VITE_SENTRY_DSN` at build) to capture exceptions.

## Rollback

```bash
# Redeploy a previous commit
git checkout <previous-sha>
# Backend: reinstall deps if changed, then restart the service
cd backend && . .venv/bin/activate && pip install -r requirements.txt
sudo systemctl restart construction-api
# Frontend: rebuild and re-sync dist/
cd ../frontend && npm ci && npm run build && rsync -a --delete dist/ /var/www/construction-planner/
# If a migration must be undone:
cd ../backend && alembic downgrade <revision>
```

## Production security checklist

- [ ] `ENVIRONMENT=production` and a strong unique `JWT_SECRET`.
- [ ] HTTPS at the edge (required for `Secure` cookies off localhost).
- [ ] `CORS_ORIGINS` lists only your real frontend origin(s).
- [ ] Strong DB password; PostgreSQL not exposed publicly.
- [ ] Backups scheduled and a restore tested.
- [ ] `SENTRY_DSN` configured; `/health` + `/ready` wired to health checks.
