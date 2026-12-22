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
   - Client polls `GET /api/v1/analytics/exports/<uuid>/` to download the generated file.
2. **Scheduled Low-Stock Digest (Celery Beat)**:
   - Runs daily at 08:00 UTC.
   - Scans active organizations for products where total balance <= `min_stock_level` and sends a summary email/log notification to `OWNER` and `MANAGER` users.

---

## Step 6.2: Lightweight API-First UI (`frontend/`)

Built strictly **after** the backend API is 100% tested:
- **Stack**: Semantic HTML5, SCSS (BEM naming, CSS custom properties, **zero** inline `style="..."`, **zero** `!important`), Vanilla ES6+ JS (`fetch` wrapper with JWT refresh & `X-Organization-ID` header).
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
   - [ ] `pytest` passes 100% (including tenant isolation, FIFO, idempotency, N+1 tests).
   - [ ] `ruff check .` passes with 0 errors.
   - [ ] `docker compose up --build` starts all 5 services cleanly.
   - [ ] `/healthz/` returns `{"status": "ok", "database": "ok", "redis": "ok"}`.
   - [ ] `/api/docs/` Swagger UI works on production URL.
