# StockFlow — Multi-Tenant B2B Inventory & Procurement SaaS

**StockFlow** is a production-grade, multi-tenant B2B SaaS platform for inventory tracking, multi-warehouse stock movements, procurement workflows, and FIFO cost accounting built on **Django**, **Django REST Framework**, **PostgreSQL**, and **Celery**.

Multiple independent companies (tenants) operate on a single backend instance with strict row-level data isolation, atomic ledger-based stock operations, idempotent API endpoints, and full OpenAPI 3.0 documentation.

---

## Core Capabilities

### MVP (Core Engine)
- **Multi-Tenancy & RBAC**: Single-database row-level tenant isolation via `X-Organization-ID` header, `OrganizationMiddleware`, and custom `TenantQuerySet` / `TenantManager`. Per-organization roles (`OWNER`, `MANAGER`, `VIEWER`).
- **Authentication**: Custom `CustomUser` model (email as login identifier) with `SimpleJWT` (access + refresh tokens with rotation & blacklisting).
- **Catalog & Multi-Warehouse**: Products with per-organization unique SKU, flexible units (`pcs`, `kg`, `l`, `box`), minimum stock thresholds, categories, and multiple warehouses.
- **Immutable Inventory Ledger**: All stock changes (`IN`, `OUT`, `TRANSFER`, `ADJUSTMENT`) are recorded as immutable `StockMovement` entries inside `transaction.atomic()` with `select_for_update()` row-level locking and database-level `CheckConstraint` (`quantity >= 0`).
- **Idempotent Operations**: Stripe-style `Idempotency-Key` header prevents duplicate stock receipts or write-offs on network retries.
- **Procurement Workflow**: `Supplier`, `PurchaseOrder`, and `PurchaseOrderItem` state machine (`DRAFT` -> `APPROVED` -> `ORDERED` -> `RECEIVED` / `CANCELLED`) with automatic stock replenishment upon receipt.
- **API-First Documentation & Testing**: Interactive Swagger/ReDoc (`drf-spectacular`), `/healthz/` readiness probe, and `pytest-django` test suite covering tenant isolation, concurrency, idempotency, and N+1 query limits.

### Advanced (Enterprise & Scale)
- **FIFO Batch Accounting**: `StockBatch` tracking with First-In-First-Out consumption and accurate Cost of Goods Sold (COGS).
- **Audit Trail**: Immutable `AuditLog` for all critical state transitions and manual adjustments.
- **Analytics & KPIs**: Inventory valuation, low-stock alerts, top-moving SKUs, and turnover metrics computed via PostgreSQL aggregations (`Subquery`, `OuterRef`, `F`).
- **Async Background Jobs**: Celery + Redis for asynchronous CSV/Excel report generation and scheduled low-stock notifications.
- **Lightweight UI & Containerization**: API-first Vanilla JS + SCSS (BEM) dashboard, Docker / `docker-compose`, and Railway production deployment.

---

## Demo Multi-Tenant Dataset

To demonstrate universal multi-tenancy and unit flexibility without domain bloat, the seed command (`python manage.py seed_demo`) creates two isolated organizations:

1. **Wine Bar Lviv (`wine-bar-lviv`)** — 2 warehouses (*Cellar*, *Bar*), categories *Wine / Snacks*, ~6 SKUs measured in `pcs`.
2. **Coffee Roastery Kyiv (`coffee-kyiv`)** — 2 warehouses (*Main Warehouse*, *Coffee Point*), categories *Beans / Milk / Syrups*, ~5 SKUs measured in `kg` and `l`.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12+, Django 5.x, Django REST Framework |
| Auth & Docs | `djangorestframework-simplejwt`, `drf-spectacular` (OpenAPI 3.0) |
| Database | PostgreSQL 16 (constraints, composite indexes, `SELECT FOR UPDATE`) |
| Async & Cache | Celery 5.x, Redis 7 |
| Testing & Quality | `pytest`, `pytest-django`, `factory-boy`, Ruff, Pylance Strict |
| Frontend (Phase 12) | Semantic HTML5, SCSS (BEM, zero `!important`), Vanilla ES6+ JS |
| Infrastructure | Docker, `docker-compose`, Gunicorn, Railway |

---

## Specification Roadmap (`spec/`)

- **Agent Workflow & STOP-Gate Rules:** [AGENTS.md](AGENTS.md)
- **Human-Friendly Ukrainian Guide:** [README_UA.md](README_UA.md)
- **Modular Spec Index:** [spec/README.md](spec/README.md)

| # | File | Scope | Stage |
|---|---|---|---|
| 00 | [00_ARCHITECTURE_AND_STANDARDS.md](spec/00_ARCHITECTURE_AND_STANDARDS.md) | System architecture, ERD, Multi-Tenancy, RBAC, Coding Standards | Foundation |
| — | [spec-security-infra.md](spec/spec-security-infra.md) | Fail-closed prod config, IDOR, RBAC, token revocation, rate limiting, Red-Team checklist | Security |
| 01 | [01_MVP_SETUP_AUTH_AND_TENANCY.md](spec/01_MVP_SETUP_AUTH_AND_TENANCY.md) | Project layout, `CustomUser`, JWT, `Organization`, `Membership`, Middleware, `/healthz/` | MVP (Phases 1–2) |
| 02 | [02_MVP_CATALOG_AND_WAREHOUSES.md](spec/02_MVP_CATALOG_AND_WAREHOUSES.md) | `Category`, `Product`, `Warehouse`, `StockBalance`, DRF CRUD, Filtering & N+1 optimization | MVP (Phases 3–4) |
| 03 | [03_MVP_INVENTORY_ENGINE_AND_IDEMPOTENCY.md](spec/03_MVP_INVENTORY_ENGINE_AND_IDEMPOTENCY.md) | `StockMovement` ledger, `InventoryService`, locking, `Idempotency-Key` | MVP (Phase 5) |
| 04 | [04_MVP_PROCUREMENT_AND_TESTS.md](spec/04_MVP_PROCUREMENT_AND_TESTS.md) | `Supplier`, `PurchaseOrder` state machine, Swagger/OpenAPI, `pytest-django` suite | MVP (Phases 6–7) |
| 05 | [05_ADVANCED_FIFO_AUDIT_AND_ANALYTICS.md](spec/05_ADVANCED_FIFO_AUDIT_AND_ANALYTICS.md) | `StockBatch` (FIFO), `AuditLog`, Analytics & KPI PostgreSQL queries | Advanced (Phases 8–10) |
| 06 | [06_ADVANCED_CELERY_UI_DOCKER_DEPLOY.md](spec/06_ADVANCED_CELERY_UI_DOCKER_DEPLOY.md) | Celery + Redis exports/alerts, Lightweight UI, Docker & Railway deployment | Advanced (Phases 11–14) |

---

## Quick Start & Usage Guide

### Recommended Onboarding Flow (Web Dashboard `/`)
1. **Register or Sign In** (Polish by default, switchable `PL ↔ UK`; Light/Dark theme switcher).
2. **Create your first Organization** (name, slug, currency — e.g., `PLN`, `UAH`, `EUR`). You become `OWNER`.
3. **Magazyny / Warehouses** -> `+ Add Warehouse` (e.g., `MAIN`).
4. **Produkty / Products** -> `+ Add Category` (optional) and `+ Add Product` (SKU, unit, min stock level, cost price).
5. **Dostawcy / Suppliers** -> `+ Add Supplier`.
6. **Zakupy / Purchase Orders** -> `+ New Purchase Order` -> click `Approve` -> `Order` -> `Receive` (automatically creates an `IN` stock movement and FIFO batch).
7. **Ruch towarów / Stock Movements** -> `+ Stock Operation` for manual `IN`, `OUT` (sale/write-off with automatic FIFO COGS), or `TRANSFER` between warehouses.

### Roles & Permissions
- **`OWNER`**: Full access — organization settings, team management, and the only role allowed to delete catalog/warehouse/supplier records.
- **`MANAGER`**: Daily operations — create/edit products, warehouses, suppliers, run stock movements, manage purchase orders, and view `AuditLog`. Cannot manage team or delete records (`403`).
- **`VIEWER`**: Read-only analyst/auditor — view dashboard, balances, movements, analytics, and export CSV. Cannot modify data or view `AuditLog` (`403`).
- **Ledger Immutability**: No role (not even `OWNER`) can edit or delete `StockMovement` or `AuditLog` history (`405`).

### Key URLs
- `/` — Bilingual SaaS Dashboard (PL/UK, Light/Dark)
- `/api/docs/` — Interactive Swagger UI (OpenAPI 3.0)
- `/healthz/` — PostgreSQL + Redis readiness probe
- `/admin/` — Platform tech-admin panel
- `/error/<code>/` — Bilingual error page preview (`400`–`503`)
