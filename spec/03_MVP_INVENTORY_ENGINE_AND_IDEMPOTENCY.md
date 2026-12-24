# 03. MVP: Inventory Engine & Idempotency (Phase 5)

## Goal
Build the atomic, ledger-based `InventoryService` that guarantees stock consistency under concurrent requests, prevents negative balances, handles deadlock-safe inter-warehouse transfers, and enforces Stripe-style `Idempotency-Key` deduplication.

---

## Step 3.1: Immutable `StockMovement` Model (`apps/inventory`)

### `StockMovement` (inherits `TenantModel`)
- `movement_type`: `CharField(max_length=16, choices=[("IN", "Receipt"), ("OUT", "Write-off / Sale"), ("TRANSFER", "Transfer"), ("ADJUSTMENT", "Adjustment")])`
- `product`: `ForeignKey("catalog.Product", on_delete=models.PROTECT, related_name="movements")`
- `source_warehouse`: `ForeignKey("warehouses.Warehouse", on_delete=models.PROTECT, null=True, blank=True, related_name="outgoing_movements")`
- `target_warehouse`: `ForeignKey("warehouses.Warehouse", on_delete=models.PROTECT, null=True, blank=True, related_name="incoming_movements")`
- `quantity`: `DecimalField(max_digits=14, decimal_places=3)` — always positive (`> 0`)
- `unit_cost`: `DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)` — required for `IN`
- `reference_type`: `CharField(max_length=32, blank=True)` (e.g., `"PURCHASE_ORDER"`, `"MANUAL"`)
- `reference_id`: `UUIDField(null=True, blank=True)`
- `note`: `TextField(blank=True)`
- `performed_by`: `ForeignKey("accounts.CustomUser", on_delete=models.PROTECT, related_name="stock_movements")`

### Database Constraints & Indexes
- `CheckConstraint(condition=Q(quantity__gt=0), name="chk_movement_qty_gt_0")`
- `CheckConstraint` ensuring:
  - `IN`: `target_warehouse IS NOT NULL AND source_warehouse IS NULL`
  - `OUT`: `source_warehouse IS NOT NULL AND target_warehouse IS NULL`
  - `TRANSFER`: `source_warehouse IS NOT NULL AND target_warehouse IS NOT NULL AND source_warehouse != target_warehouse`
- `Index(fields=["organization", "-created_at"])`
- `Index(fields=["organization", "product", "-created_at"])`

---

## Step 3.2: `InventoryService` (`apps/inventory/services.py`)

All stock mutations MUST go through `InventoryService`:

1. **`receive_stock(org, product, target_warehouse, quantity, unit_cost, user, reference_type="", reference_id=None, note="") -> StockMovement`**
   - Runs inside `with transaction.atomic():`
   - Validates `product.organization_id == org.id` and `target_warehouse.organization_id == org.id`.
   - Locks or creates `StockBalance` via `select_for_update()`.
   - Increments `balance.quantity += quantity` and saves.
   - Creates `StockMovement(movement_type="IN", ...)`.

2. **`write_off_stock(org, product, source_warehouse, quantity, user, note="") -> StockMovement`**
   - Runs inside `with transaction.atomic():`
   - Locks `StockBalance` with `select_for_update()`.
   - If `balance is None` or `balance.quantity < quantity`: raises `InsufficientStockError` (mapped to HTTP `409 Conflict`).
   - Decrements `balance.quantity -= quantity` and saves.
   - Creates `StockMovement(movement_type="OUT", ...)`.

3. **`transfer_stock(org, product, source_warehouse, target_warehouse, quantity, user, note="") -> StockMovement`**
   - Runs inside `with transaction.atomic():`
   - Validates `source_warehouse.id != target_warehouse.id`.
   - **Deadlock Prevention**: Locks the two `StockBalance` rows in deterministic UUID ascending order (`sorted([source_warehouse.id, target_warehouse.id])`) using `select_for_update()`.
   - Verifies `source_balance.quantity >= quantity`, otherwise raises `InsufficientStockError` (`409 Conflict`).
   - Updates both balances and creates `StockMovement(movement_type="TRANSFER", ...)`.

4. **`adjust_stock(org, product, warehouse, new_quantity, user, note="") -> StockMovement`**
   - Computes delta (`new_quantity - current_quantity`) inside `transaction.atomic()` with `select_for_update()`.
   - Records `StockMovement(movement_type="ADJUSTMENT", ...)` with audit note.
   - If the locked balance cannot be reconciled with open FIFO batches, raise an inventory invariant error mapped to `409`; never value missing batch quantity from `Product.default_cost_price`.

---

## Step 3.3: Stripe-Style `Idempotency-Key` (`apps/common`)

### `IdempotencyRecord` (inherits `TenantModel`)
- `key`: `CharField(max_length=128)`
- `endpoint`: `CharField(max_length=255)`
- `request_hash`: `CharField(max_length=64)` (SHA-256 of canonical request body)
- `response_status`: `PositiveSmallIntegerField()`
- `response_body`: `JSONField()`
- **Constraint**: `UniqueConstraint(fields=["organization", "key", "endpoint"], name="uniq_idempotency_org_key_ep")`

### Behavior on `POST /api/v1/inventory/movements/`
1. If `Idempotency-Key` header is present:
   - Look up `(organization, key, endpoint)`.
   - If found and `request_hash` matches: immediately return cached `(response_status, response_body)` with header `Idempotent-Replayed: true` (do **not** mutate stock again).
   - If found and `request_hash` differs: return `422 Unprocessable Entity` (`"Idempotency-Key reused with different payload"`).
   - If not found: create a unique in-transaction reservation, execute `InventoryService`, save the response body/status on that same record, and commit all of it in one `transaction.atomic()` block.
   - If a concurrent request wins the unique reservation, reload its committed record and replay the response. A same-key/different-payload race returns `422`; it must never return a raw `IntegrityError` or commit a second stock mutation.
   - Reject keys longer than 128 characters with `400`.

---

## Step 3.4: Inventory Endpoints (`/api/v1/inventory/`)

| Method | Endpoint | Permission | Description |
|---|---|---|---|
| `GET` | `/api/v1/inventory/movements/` | `IsOrgViewer` | Filter by `movement_type`, `product`, `warehouse`, `date_from`, `date_to` |
| `POST` | `/api/v1/inventory/movements/` | `IsOrgManager` | Execute `IN`, `OUT`, `TRANSFER`, or `ADJUSTMENT` (supports `Idempotency-Key`) |
| `GET` | `/api/v1/inventory/movements/<uuid>/` | `IsOrgViewer` | Retrieve single immutable movement |

---

## Acceptance Criteria
- [x] `OUT` or `TRANSFER` exceeding available balance returns `409 Conflict` and leaves DB unchanged.
- [x] Sending the same `POST /api/v1/inventory/movements/` twice with the same `Idempotency-Key` increments stock only **once** and returns `Idempotent-Replayed: true` on the second call.
- [x] Reusing an `Idempotency-Key` with a different `quantity` returns `422`.
- [x] `StockMovement` cannot be updated or deleted via API (`405 Method Not Allowed`).

---

## Post-Production Hardening Notes (Verified)
- **Manual `IN` Unit Cost Persistence:** `InventoryService.receive_stock()` updates `Product.default_cost_price` to the latest received `unit_cost`, and the UI `IN` modal auto-fills `unit_cost` from `product.default_cost_price`.
- **In-Stock Guard for `OUT` / `TRANSFER`:** The UI movement modal filters the product selector to in-stock items (`quantity > 0`) for the chosen warehouse and displays an immediate localized warning if requested `quantity > available` (complementing server-side `409 Conflict`).
