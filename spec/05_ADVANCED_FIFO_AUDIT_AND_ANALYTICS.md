# 05. Advanced: FIFO Cost Accounting, Audit Trail & Analytics (Phases 8–10)

## Goal
Upgrade the inventory engine with First-In-First-Out (FIFO) batch cost tracking, add an immutable `AuditLog` for compliance, and expose PostgreSQL-powered Analytics & KPI endpoints.

---

## Step 5.1: FIFO Batch Accounting (`apps/inventory`)

### `StockBatch` (inherits `TenantModel`)
- `product`: `ForeignKey("catalog.Product", on_delete=models.PROTECT, related_name="batches")`
- `warehouse`: `ForeignKey("warehouses.Warehouse", on_delete=models.PROTECT, related_name="batches")`
- `source_movement`: `ForeignKey(StockMovement, on_delete=models.PROTECT, related_name="created_batches")`
- `initial_quantity`: `DecimalField(max_digits=14, decimal_places=3)`
- `remaining_quantity`: `DecimalField(max_digits=14, decimal_places=3)`
- `unit_cost`: `DecimalField(max_digits=12, decimal_places=2)`
- `received_at`: `DateTimeField(db_index=True)`
- **Constraints**:
  - `CheckConstraint(condition=Q(remaining_quantity__gte=0), name="chk_batch_rem_gte_0")`
  - `CheckConstraint(condition=Q(remaining_quantity__lte=F("initial_quantity")), name="chk_batch_rem_lte_init")`
- **Index**: `Index(fields=["organization", "warehouse", "product", "received_at"])`

### FIFO Integration in `InventoryService`
1. **On `IN` (Receipt)**:
   - Creates a new `StockBatch` with `initial_quantity = remaining_quantity = quantity` and `unit_cost`.
2. **On `OUT` (Write-off / Sale)**:
   - Queries open batches (`remaining_quantity > 0`) ordered by `received_at ASC` with `select_for_update()`.
   - Consumes oldest batches first until `quantity` is satisfied.
   - Computes exact **COGS (Cost of Goods Sold)** = sum(`consumed_qty * batch.unit_cost`) and stores weighted `unit_cost` on the `OUT` `StockMovement`.
3. **On `TRANSFER`**:
   - Consumes FIFO batches from `source_warehouse` and creates corresponding batches in `target_warehouse` preserving original `unit_cost` and `received_at`.
4. **Batch/Balance Reconciliation**:
   - If an `OUT`, `TRANSFER`, or downward `ADJUSTMENT` requires more quantity than open FIFO batches record, roll the transaction back and return `409 Conflict`.
   - Do not hide missing batch records by using `Product.default_cost_price`; that price is a replenishment default, not evidence for historical COGS.

---

## Step 5.2: Immutable Audit Trail (`apps/audit`)

### `AuditLog` (inherits `TenantModel`)
- `actor`: `ForeignKey("accounts.CustomUser", on_delete=models.SET_NULL, null=True)`
- `action`: `CharField(max_length=64)` (e.g., `"PO_RECEIVED"`, `"STOCK_ADJUSTED"`, `"MEMBER_ROLE_CHANGED"`)
- `entity_type`: `CharField(max_length=64)` (e.g., `"PurchaseOrder"`, `"Product"`)
- `entity_id`: `UUIDField()`
- `before_state`: `JSONField(null=True, blank=True)`
- `after_state`: `JSONField(null=True, blank=True)`
- `ip_address`: `GenericIPAddressField(null=True, blank=True)`
- **Index**: `Index(fields=["organization", "-created_at"])`
- Audit member addition/reactivation, role changes, deactivation, and invite issuance. Never store invite tokens, passwords, JWTs, or other credentials in audit state.

### Endpoint
- `GET /api/v1/audit/logs/` (`IsOrgManager` / `IsOrgOwner`): filter by `action`, `entity_type`, `actor`, `date_from`, `date_to`. Read-only.

---

## Step 5.3: Analytics & KPIs (`apps/analytics`)

All endpoints use PostgreSQL-level aggregations (`Sum`, `F`, `Coalesce`, `Subquery`, `OuterRef`) — no Python-side loops over full tables.

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/analytics/summary/` | Total active SKUs, total stock units, total inventory valuation (`SUM(batch.remaining_quantity * batch.unit_cost)`), low-stock SKU count |
| `GET` | `/api/v1/analytics/low-stock/` | Products where total stock across warehouses <= `min_stock_level`, with deficit quantity |
| `GET` | `/api/v1/analytics/top-moving/` | Top N products by `OUT` movement volume over `?days=30` |
| `GET` | `/api/v1/analytics/valuation-by-warehouse/` | Inventory value grouped by warehouse |

---

## Acceptance Criteria
- [x] FIFO test: Receive 10 units @ 100 UAH, then 10 units @ 150 UAH; write off 12 units -> COGS = `10*100 + 2*150 = 1300 UAH`, remaining batch has 8 units @ 150 UAH.
- [x] `AuditLog` records every PO state transition and manual stock adjustment.
- [x] Analytics endpoints execute in <= 3 SQL queries each and respect tenant isolation.

---

## Post-Production Hardening Notes (Verified)
- **Catalog/Warehouse/Supplier Edit Auditing:** `PATCH` updates on `Product`, `Warehouse`, and `Supplier` record `PRODUCT_UPDATED`, `WAREHOUSE_UPDATED`, and `SUPPLIER_UPDATED` events (with `before_state`/`after_state`) in `AuditLog`.
- **Localized Audit & HTML/CSV Analytics Report:** `AuditLog` actions/entities are localized in PL/UK. Analytics displays the full stock balance report as an HTML table alongside one-click UTF-8 BOM `.csv` file download.
