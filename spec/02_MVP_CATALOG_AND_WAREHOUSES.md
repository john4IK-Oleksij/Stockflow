# 02. MVP: Product Catalog & Warehouses (Phases 3–4)

## Goal
Implement tenant-isolated Product Catalog (`Category`, `Product`) and Multi-Warehouse storage (`Warehouse`, `StockBalance`) with PostgreSQL constraints, composite indexes, DRF filtering/search, and N+1 query protection.

---

## Step 2.1: Product Catalog (`apps/catalog`)

### Models
1. **`Category`** (inherits `TenantModel`):
   - `name`: `CharField(max_length=100)`
   - `description`: `TextField(blank=True)`
   - **Constraint**: `UniqueConstraint(fields=["organization", "name"], name="uniq_category_org_name")`

2. **`Product`** (inherits `TenantModel`):
   - `category`: `ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name="products")`
   - `sku`: `CharField(max_length=64)` — stock keeping unit
   - `name`: `CharField(max_length=200)`
   - `unit`: `CharField(max_length=16, choices=[("pcs", "Pieces"), ("kg", "Kilograms"), ("l", "Liters"), ("box", "Boxes")], default="pcs")`
   - `min_stock_level`: `DecimalField(max_digits=12, decimal_places=3, default=Decimal("0.000"))`
   - `default_cost_price`: `DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))`
   - `is_active`: `BooleanField(default=True)`
   - **Constraints**:
     - `UniqueConstraint(fields=["organization", "sku"], name="uniq_product_org_sku")`
     - `CheckConstraint(condition=Q(min_stock_level__gte=0), name="chk_product_min_stock_gte_0")`
     - `CheckConstraint(condition=Q(default_cost_price__gte=0), name="chk_product_cost_gte_0")`
   - **Indexes**:
     - `Index(fields=["organization", "sku"])`
     - `Index(fields=["organization", "is_active", "name"])`

### Validation Rules
- When creating/updating a `Product` with a `category`, verify `category.organization_id == request.organization.id` (prevent cross-tenant FK injection!).

### Catalog Endpoints (`/api/v1/catalog/`)
| Method | Endpoint | Permission | Features |
|---|---|---|---|
| `GET/POST` | `/api/v1/catalog/categories/` | `IsOrgViewer` / `IsOrgManager` | Pagination, search by `name` |
| `GET/PATCH/DELETE` | `/api/v1/catalog/categories/<uuid>/` | `IsOrgViewer` / `IsOrgManager` | Tenant-scoped lookup |
| `GET/POST` | `/api/v1/catalog/products/` | `IsOrgViewer` / `IsOrgManager` | Filter by `category`, `unit`, `is_active`; search by `sku`, `name`; order by `name`, `created_at` |
| `GET/PATCH/DELETE` | `/api/v1/catalog/products/<uuid>/` | `IsOrgViewer` / `IsOrgManager` | Soft-deactivate (`is_active=False`) preferred over hard delete if movements exist |

---

## Step 2.2: Warehouses & Stock Balances (`apps/warehouses`)

### Models
1. **`Warehouse`** (inherits `TenantModel`):
   - `name`: `CharField(max_length=120)`
   - `code`: `CharField(max_length=32)` (e.g., `WH-MAIN`, `BAR-01`)
   - `address`: `CharField(max_length=255, blank=True)`
   - `is_active`: `BooleanField(default=True)`
   - **Constraint**: `UniqueConstraint(fields=["organization", "code"], name="uniq_warehouse_org_code")`

2. **`StockBalance`** (inherits `TenantModel`):
   - `warehouse`: `ForeignKey(Warehouse, on_delete=models.CASCADE, related_name="balances")`
   - `product`: `ForeignKey(Product, on_delete=models.CASCADE, related_name="balances")`
   - `quantity`: `DecimalField(max_digits=14, decimal_places=3, default=Decimal("0.000"))`
   - **Constraints**:
     - `UniqueConstraint(fields=["organization", "warehouse", "product"], name="uniq_balance_org_wh_prod")`
     - `CheckConstraint(condition=Q(quantity__gte=0), name="chk_balance_qty_gte_0")`
   - **Indexes**:
     - `Index(fields=["organization", "warehouse"])`
     - `Index(fields=["organization", "product"])`

### Warehouse Endpoints (`/api/v1/warehouses/`)
| Method | Endpoint | Permission | Description |
|---|---|---|---|
| `GET/POST` | `/api/v1/warehouses/` | `IsOrgViewer` / `IsOrgManager` | List / create warehouses |
| `GET/PATCH/DELETE` | `/api/v1/warehouses/<uuid>/` | `IsOrgViewer` / `IsOrgManager` | Retrieve / update warehouse |
| `GET` | `/api/v1/warehouses/balances/` | `IsOrgViewer` | Read-only stock balances; filter by `warehouse`, `product`, `low_stock=true` |

> **Important**: `StockBalance` has **NO** `POST/PUT/PATCH/DELETE` endpoints. Balances are mutated exclusively by `InventoryService` (Phase 5).

---

## Step 2.3: N+1 Prevention & Serializer Design
- `ProductViewSet.get_queryset()`: `.select_related("category")` + annotated `total_stock` via `Sum("balances__quantity")`.
- `StockBalanceViewSet.get_queryset()`: `.select_related("warehouse", "product", "product__category")`.

---

## Acceptance Criteria
- [x] Two different organizations can create products with the same `sku` (`WINE-001`) without conflict.
- [x] The same organization cannot create duplicate `sku` (returns `400 Bad Request`).
- [x] Assigning a `category` belonging to Organization B while creating a `Product` in Organization A returns `400 Bad Request`.
- [x] `GET /api/v1/warehouses/balances/?low_stock=true` returns only items where `quantity <= product.min_stock_level`.
- [x] `GET /api/v1/catalog/products/` executes in <= 3 SQL queries regardless of item count.
