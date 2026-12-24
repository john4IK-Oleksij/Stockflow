# 04. MVP: Procurement Workflow, OpenAPI & Testing (Phases 6–7)

## Goal
Implement Suppliers and Purchase Orders with a strict state machine that automatically triggers atomic stock receipts on delivery, document the full API with OpenAPI/Swagger, and build a comprehensive `pytest-django` test suite.

---

## Step 4.1: Suppliers & Purchase Orders (`apps/procurement`)

### Models
1. **`Supplier`** (inherits `TenantModel`):
   - `name`: `CharField(max_length=150)`
   - `email`: `EmailField(blank=True)`
   - `phone`: `CharField(max_length=32, blank=True)`
   - `address`: `CharField(max_length=255, blank=True)`
   - `is_active`: `BooleanField(default=True)`
   - **Constraint**: `UniqueConstraint(fields=["organization", "name"], name="uniq_supplier_org_name")`

2. **`PurchaseOrder`** (inherits `TenantModel`):
   - `supplier`: `ForeignKey(Supplier, on_delete=models.PROTECT, related_name="purchase_orders")`
   - `warehouse`: `ForeignKey("warehouses.Warehouse", on_delete=models.PROTECT, related_name="purchase_orders")`
   - `status`: `CharField(max_length=16, choices=[("DRAFT", "Draft"), ("APPROVED", "Approved"), ("ORDERED", "Ordered"), ("RECEIVED", "Received"), ("CANCELLED", "Cancelled")], default="DRAFT")`
   - `order_number`: `CharField(max_length=32)` (unique per org, e.g., `PO-2026-0001`)
   - `expected_date`: `DateField(null=True, blank=True)`
   - `received_at`: `DateTimeField(null=True, blank=True)`
   - `created_by`: `ForeignKey("accounts.CustomUser", on_delete=models.PROTECT, related_name="created_pos")`
   - `notes`: `TextField(blank=True)`
   - **Constraint**: `UniqueConstraint(fields=["organization", "order_number"], name="uniq_po_org_number")`

3. **`PurchaseOrderItem`** (inherits `BaseModel`):
   - `purchase_order`: `ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="items")`
   - `product`: `ForeignKey("catalog.Product", on_delete=models.PROTECT, related_name="po_items")`
   - `quantity`: `DecimalField(max_digits=14, decimal_places=3)` (`> 0`)
   - `unit_cost`: `DecimalField(max_digits=12, decimal_places=2)` (`>= 0`)
   - **Constraints**:
     - `UniqueConstraint(fields=["purchase_order", "product"], name="uniq_po_item_product")`
     - `CheckConstraint(condition=Q(quantity__gt=0), name="chk_po_item_qty_gt_0")`
     - `CheckConstraint(condition=Q(unit_cost__gte=0), name="chk_po_item_cost_gte_0")`

---

## Step 4.2: Purchase Order State Machine (`apps/procurement/services.py`)

Allowed transitions:
- `DRAFT` -> `APPROVED` (requires at least 1 item)
- `APPROVED` -> `ORDERED`
- `ORDERED` -> `RECEIVED`
- `DRAFT` / `APPROVED` / `ORDERED` -> `CANCELLED`
- `RECEIVED` and `CANCELLED` are **terminal states** (any further transition raises `InvalidStateTransitionError` -> HTTP `409 Conflict`).

### Concurrent DRAFT Editing
- `ProcurementService.update_draft_order()` locks the `PurchaseOrder` with `select_for_update()` and checks `status == DRAFT` under that lock before updating fields or replacing line items.
- Approval and every other state transition lock the same PO row. A concurrent edit either commits before approval or returns `409` after approval; it cannot change approved/orderable line items.
- Views and serializers handle HTTP parsing/validation and delegate PO mutations to `ProcurementService`.

### Receiving Workflow (`ProcurementService.receive_order(po, user)`)
Inside `with transaction.atomic():`:
1. Lock `PurchaseOrder` with `select_for_update()`.
2. Verify `po.status == "ORDERED"`.
3. For each `item` in `po.items.select_related("product")`:
   - Call `InventoryService.receive_stock(org=po.organization, product=item.product, target_warehouse=po.warehouse, quantity=item.quantity, unit_cost=item.unit_cost, user=user, reference_type="PURCHASE_ORDER", reference_id=po.id)`.
4. Set `po.status = "RECEIVED"`, `po.received_at = timezone.now()`, and save.

### Procurement Endpoints (`/api/v1/procurement/`)
| Method | Endpoint | Permission | Description |
|---|---|---|---|
| `GET/POST` | `/api/v1/procurement/suppliers/` | `IsOrgViewer` / `IsOrgManager` | Supplier CRUD |
| `GET/POST` | `/api/v1/procurement/orders/` | `IsOrgViewer` / `IsOrgManager` | Create `DRAFT` PO with nested `items` |
| `GET/PATCH` | `/api/v1/procurement/orders/<uuid>/` | `IsOrgViewer` / `IsOrgManager` | Edit allowed only while `status == "DRAFT"` |
| `POST` | `/api/v1/procurement/orders/<uuid>/approve/` | `IsOrgManager` | Transition `DRAFT` -> `APPROVED` |
| `POST` | `/api/v1/procurement/orders/<uuid>/order/` | `IsOrgManager` | Transition `APPROVED` -> `ORDERED` |
| `POST` | `/api/v1/procurement/orders/<uuid>/receive/` | `IsOrgManager` | Transition `ORDERED` -> `RECEIVED` + atomic stock `IN` |
| `POST` | `/api/v1/procurement/orders/<uuid>/cancel/` | `IsOrgManager` | Transition to `CANCELLED` |

---

## Step 4.3: OpenAPI / Swagger Documentation (`drf-spectacular`)

- `GET /api/schema/` — OpenAPI 3.0 YAML/JSON schema.
- `GET /api/docs/` — Swagger UI with JWT Bearer auth and global `X-Organization-ID` parameter documentation.
- `GET /api/redoc/` — ReDoc UI.

---

## Step 4.4: MVP Test Suite (`pytest-django` + `factory-boy`)

Create structured tests in `tests/`:
1. `test_auth_and_tenancy.py`:
   - User from Org A cannot read/modify Org B's products, warehouses, balances, movements, or POs (`403` / `404`).
   - `VIEWER` cannot `POST`/`PATCH`/`DELETE` (`403`).
2. `test_inventory_engine.py`:
   - `IN`, `OUT`, `TRANSFER`, `ADJUSTMENT` math accuracy.
   - Insufficient stock returns `409` and rolls back transaction.
   - `Idempotency-Key` replay returns `Idempotent-Replayed: true` without double-counting.
3. `test_procurement_workflow.py`:
   - Full `DRAFT` -> `APPROVED` -> `ORDERED` -> `RECEIVED` flow increases `StockBalance` and creates `StockMovement` with `reference_id=po.id`.
   - Receiving an already `RECEIVED` or `DRAFT` PO returns `409`.
4. `test_n_plus_one.py`:
   - Uses `django_assert_max_num_queries` on `/catalog/products/`, `/warehouses/balances/`, `/inventory/movements/`, `/procurement/orders/` with 20+ seeded records.

---

## Acceptance Criteria
- [x] All MVP tests pass via `pytest` with 0 failures.
- [x] Swagger UI renders cleanly at `/api/docs/` with 0 `drf-spectacular` schema warnings.
- [x] `ruff check .` passes with 0 errors.

---

## Post-Production Hardening Notes (Verified)
- **Last Purchase Price Auto-Fill:** `ProcurementService.receive_order()` persists `item.unit_cost` back to `Product.default_cost_price`, and the PO creation modal auto-fills `unit_cost` whenever a product is selected.
- **Localized PO Actions:** UI action buttons are localized in PL (`Zatwierdź`, `Zamów`, `Przyjmij na magazyn`) and UK (`Затвердити`, `Замовити`, `Прийняти на склад`).
