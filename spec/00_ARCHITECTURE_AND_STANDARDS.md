# 00. Architecture, Data Model & Engineering Standards

## 1. Architectural Principles

1. **API-First Design**: Every business operation is exposed as a versioned REST endpoint under `/api/v1/` with OpenAPI 3.0 schema (`drf-spectacular`).
2. **Thin Views, Fat Services**: DRF `APIView` / `ViewSet` classes handle only HTTP parsing, permission checks, serialization, and response formatting. All business logic, database transactions, and row locking live in dedicated `services.py` modules.
3. **Immutable Ledger for Inventory**: `StockBalance.quantity` is a materialized projection. It is **never** edited directly via CRUD. Every change MUST go through `InventoryService`, which writes an immutable `StockMovement` row and atomically updates `StockBalance`.
4. **Defense-in-Depth Multi-Tenancy**: Tenant isolation is enforced at three layers:
   - **Middleware**: Resolves `request.organization` from `X-Organization-ID` header and validates `Membership`.
   - **ORM Manager**: Custom `TenantQuerySet.for_org(org)` ensures queries cannot accidentally leak cross-tenant rows.
   - **Database Constraints**: Composite `UniqueConstraint` includes `organization` (e.g., `(organization, sku)`), so two tenants can safely use identical SKUs or warehouse names.

---

## 2. Project Directory Layout

```text
stockflow/
├── config/
│   ├── settings/
│   │   ├── base.py
│   │   ├── local.py
│   │   └── production.py
│   ├── urls.py
│   ├── wsgi.py
│   └── celery.py
├── apps/
│   ├── common/           # BaseModel (UUID, timestamps), TenantManager, IdempotencyRecord, HealthCheck
│   ├── accounts/         # CustomUser (email login), JWT auth endpoints
│   ├── organizations/    # Organization, Membership, OrganizationMiddleware, RBAC permissions
│   ├── catalog/          # Category, Product
│   ├── warehouses/       # Warehouse, StockBalance
│   ├── inventory/        # StockMovement, StockBatch (FIFO), InventoryService
│   ├── procurement/      # Supplier, PurchaseOrder, PurchaseOrderItem, ProcurementService
│   ├── audit/            # AuditLog, AuditService
│   └── analytics/        # KPI & reporting endpoints, Celery export tasks
├── frontend/             # Phase 12: Lightweight HTML/SCSS (BEM)/Vanilla JS client
├── spec/                 # Detailed step-by-step specifications
├── tests/                # Cross-app integration, concurrency, N+1, and quality tests
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml        # Ruff & Pytest configuration
└── manage.py
```

---

## 3. Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    CustomUser ||--o{ Membership : has
    Organization ||--o{ Membership : has
    Organization ||--o{ Category : owns
    Organization ||--o{ Product : owns
    Organization ||--o{ Warehouse : owns
    Organization ||--o{ Supplier : owns
    Organization ||--o{ PurchaseOrder : owns
    Organization ||--o{ StockMovement : owns
    Organization ||--o{ AuditLog : owns

    Category ||--o{ Product : classifies
    Product ||--o{ StockBalance : tracked_in
    Warehouse ||--o{ StockBalance : stores
    Product ||--o{ StockMovement : moved_in
    Warehouse ||--o{ StockMovement : source_or_dest
    Product ||--o{ StockBatch : batched_in
    Warehouse ||--o{ StockBatch : stored_in

    Supplier ||--o{ PurchaseOrder : fulfills
    PurchaseOrder ||--o{ PurchaseOrderItem : contains
    Product ||--o{ PurchaseOrderItem : ordered_as
```

---

## 4. Multi-Tenancy Resolution Flow

1. Client authenticates via `POST /api/v1/auth/token/` and receives `access` + `refresh` JWTs.
2. Client calls `GET /api/v1/organizations/` to list organizations they belong to.
3. For all tenant-scoped endpoints, client sends:
   - `Authorization: Bearer <access_token>`
   - `X-Organization-ID: <organization_uuid>`
4. `OrganizationMiddleware` (or DRF mixin/permission) verifies:
   - Header is a valid UUID.
   - `Organization` exists and `is_active=True`.
   - Authenticated user has an active `Membership` in that organization.
   - Attaches `request.organization` and `request.membership` (with role).
   - Returns `400 Bad Request` if header is missing/malformed, `403 Forbidden` if user is not a member.

---

## 5. Role-Based Access Control (RBAC) Matrix

| Capability | `OWNER` | `MANAGER` | `VIEWER` |
|---|:---:|:---:|:---:|
| View organization, catalog, warehouses, balances, movements, POs | Yes | Yes | Yes |
| Manage organization settings & invite/remove members | Yes | No | No |
| Create/update Categories, Products, Warehouses, Suppliers | Yes | Yes | No |
| Execute Stock Movements (`IN`, `OUT`, `TRANSFER`, `ADJUSTMENT`) | Yes | Yes | No |
| Create & Edit `DRAFT` Purchase Orders | Yes | Yes | No |
| Approve / Receive / Cancel Purchase Orders | Yes | Yes | No |
| View Analytics & Trigger Async CSV/Excel Exports | Yes | Yes | Yes |
| View `AuditLog` | Yes | Yes | No |

---

## 6. Strict Engineering & Security Standards

All code written for StockFlow MUST comply with:

1. **Typing & Linting**:
   - Strict type annotations on all service functions, views, and helpers (Pylance Strict compatible).
   - `ruff check .` and `ruff format --check .` must exit with `0` errors (line length <= 100).
   - No unused imports (`F401`).
2. **Security**:
   - Zero hardcoded secrets, tokens, or passwords; all configuration via environment variables (`django-environ`).
   - Strict Django HTML escaping in `admin.py` and templates: use `format_html` / `format_html_join` / `escape()`. Never interpolate untrusted data with f-strings inside `mark_safe()`.
   - Zero bare `except Exception: pass`. Every caught exception must be logged with `logger.exception(...)` or re-raised as a domain exception.
3. **Database Performance**:
   - All list/detail ViewSets must use `select_related` / `prefetch_related` to prevent N+1 queries.
   - Verified automatically via `django_assert_max_num_queries` in `pytest`.
4. **Frontend Standards (Phase 12)**:
   - Semantic HTML5, BEM naming in SCSS, zero inline `style="..."` attributes, zero `!important` overrides.
