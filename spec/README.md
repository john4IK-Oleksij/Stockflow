# StockFlow — Specification Index (`spec/`)

> **Authoritative workflow & agent rules:** [../AGENTS.md](../AGENTS.md)  
> **Human-friendly Ukrainian guide:** [../README_UA.md](../README_UA.md)  
> **Note:** Specifications describe the target state. Checkmarks or prose here are **not** proof of implementation or verification.

---

## Module Map (Read Only Relevant Files)

| File | Stage | When to Read |
|---|---|---|
| [00_ARCHITECTURE_AND_STANDARDS.md](00_ARCHITECTURE_AND_STANDARDS.md) | Foundation | System architecture, folder layout, ERD, `X-Organization-ID` flow, RBAC matrix |
| [spec-security-infra.md](spec-security-infra.md) | Foundation | **Mandatory for every security-sensitive task:** fail-closed prod config, IDOR, RBAC, token revocation, rate limiting, Red-Team checklist |
| [01_MVP_SETUP_AUTH_AND_TENANCY.md](01_MVP_SETUP_AUTH_AND_TENANCY.md) | MVP (Phases 1–2) | Project bootstrap, `CustomUser`, JWT auth, `Organization`, `Membership`, `/healthz/`, `seed_demo` |
| [02_MVP_CATALOG_AND_WAREHOUSES.md](02_MVP_CATALOG_AND_WAREHOUSES.md) | MVP (Phases 3–4) | `Category`, `Product`, `Warehouse`, `StockBalance`, constraints, filtering, N+1 protection |
| [03_MVP_INVENTORY_ENGINE_AND_IDEMPOTENCY.md](03_MVP_INVENTORY_ENGINE_AND_IDEMPOTENCY.md) | MVP (Phase 5) | Immutable `StockMovement` ledger, `InventoryService`, deadlock-safe locking, `Idempotency-Key` |
| [04_MVP_PROCUREMENT_AND_TESTS.md](04_MVP_PROCUREMENT_AND_TESTS.md) | MVP (Phases 6–7) | `Supplier`, `PurchaseOrder` state machine, OpenAPI/Swagger, `pytest-django` test suite |
| [05_ADVANCED_FIFO_AUDIT_AND_ANALYTICS.md](05_ADVANCED_FIFO_AUDIT_AND_ANALYTICS.md) | Advanced (Phases 8–10) | `StockBatch` (FIFO & COGS), `AuditLog`, PostgreSQL Analytics & KPIs |
| [06_ADVANCED_CELERY_UI_DOCKER_DEPLOY.md](06_ADVANCED_CELERY_UI_DOCKER_DEPLOY.md) | Advanced (Phases 11–14) | Celery + Redis exports/alerts, Lightweight BEM UI, Docker, Railway deployment |
| [07_POST_MVP_UX_AND_HARDENING.md](07_POST_MVP_UX_AND_HARDENING.md) | Post-MVP Hardening | Self-service SaaS cabinet (PL/UK, Light/Dark), RBAC UI guards, Origami preloader, Fullscreen error page, Clean Tech-Admin `/admin/` |
