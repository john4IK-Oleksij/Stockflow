# 06. Advanced: Celery Async Jobs, Lightweight UI, Docker & Deployment (Phases 11–14)

## Goal
Add asynchronous background processing (Celery + Redis) for CSV/Excel exports and low-stock alerts, build a clean API-first Vanilla JS + SCSS dashboard, containerize the stack with Docker, and prepare Railway production deployment.

---

## Step 6.1: Celery + Redis Async Processing (`config/celery.py`, `apps/analytics/tasks.py`)

### Infrastructure
- Redis as Celery broker & result backend (`CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`).
- Extend `/healthz/` to check both PostgreSQL and Redis connectivity.

### Background Tasks
1. **Async Stock Report Export (`POST /api/v1/analytics/exports/`)**:
   - Accepts `format` (`csv` or `xlsx`) and optional `warehouse` filter.
   - Creates an `ExportJob` record (`PENDING` -> `PROCESSING` -> `COMPLETED` / `FAILED`) and dispatches Celery task.
   - The create endpoint returns job metadata without file contents. Client polls `GET /api/v1/analytics/exports/<uuid>/` and downloads the finished file from `GET /api/v1/analytics/exports/<uuid>/download/`.
   - `xlsx` is a valid XLSX workbook; it must never be CSV with an `.xlsx` extension. CSV text cells beginning with spreadsheet formula characters are neutralized.
   - Export generation uses a stricter per-user rate limit than ordinary writes and all status/download queries are tenant-scoped.
2. **Scheduled Low-Stock Digest (Celery Beat)**:
   - Runs daily at 08:00 UTC.
   - Scans active organizations for products where total balance <= `min_stock_level` and sends a summary email/log notification to `OWNER` and `MANAGER` users.

---

## Step 6.2: Lightweight API-First UI (`frontend/`)

Built strictly **after** the backend API is 100% tested:
- **Stack**: Semantic HTML5, SCSS (BEM naming, CSS custom properties, **zero** inline `style="..."`, **zero** `!important`), Vanilla ES6+ JS (`fetch` wrapper with JWT refresh & `X-Organization-ID` header).
- Async exports poll until completion and download through the authenticated tenant-scoped file endpoint; status JSON does not carry the file body.
- **Views**:
  1. Login & Organization Switcher.
  2. Dashboard KPI cards (Total Valuation, Low-Stock Alerts, Recent Movements).
  3. Inventory & Stock Balances table with quick `IN` / `OUT` / `TRANSFER` modal (automatically generates `crypto.randomUUID()` for `Idempotency-Key`).
  4. Purchase Orders list & one-click status transitions (`Approve`, `Order`, `Receive`).

---

## Step 6.3: Docker & `docker-compose.yml`

### Services
- `web`: Django + Gunicorn (`python:3.12-slim`, non-root user, healthcheck on `/healthz/`).
- `db`: `postgres:16-alpine` with persistent volume.
- `redis`: `redis:7-alpine`.
- `celery_worker`: `celery -A config worker -l info`.
- `celery_beat`: `celery -A config beat -l info`.

---

## Step 6.4: Production Hardening & Railway Deployment

1. **Security Settings (`config/settings/production.py`)**:
   - `DEBUG = False`
   - `SECURE_SSL_REDIRECT = True`, `SESSION_COOKIE_SECURE = True`, `CSRF_COOKIE_SECURE = True`
   - `SECURE_HSTS_SECONDS = 31536000`
   - `ALLOWED_HOSTS` and `CORS_ALLOWED_ORIGINS` strictly from environment variables.
2. **Static Files**: WhiteNoise (`CompressedManifestStaticFilesStorage`).
3. **Database Migrations**: Run `python manage.py migrate --noinput` as Railway release command.
4. **Final Verification Checklist**:
   - [x] `pytest` passes 100% (including tenant isolation, FIFO, idempotency, N+1 tests).
   - [x] `ruff check .` passes with 0 errors.
   - [ ] `docker compose up --build` starts all 5 services cleanly.
   - [ ] `/healthz/` returns `{"status": "ok", "database": "ok", "redis": "ok"}`.
   - [ ] `/api/docs/` Swagger UI works on production URL.

---

## Post-Production Deployment Fixes (Verified on Railway)
- **Non-Root Container `PATH`:** `Dockerfile` sets `PATH="/app/.venv/bin:$PATH"` and invokes `python`/`gunicorn` directly (never `uv run` at runtime, avoiding `/nonexistent/.cache/uv: Permission denied` under non-root `appuser`).
- **Dynamic Railway `$PORT` & Staticfiles:** `Dockerfile` `CMD` executes `python manage.py migrate --noinput && python manage.py collectstatic --noinput && gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 3`, eliminating `502 Bad Gateway` port mismatches and missing `/app/staticfiles/` warnings.
- **Usage Documentation:** `README.md` and `README_UA.md` include Quick Start onboarding flow, RBAC matrix, and key URLs.
