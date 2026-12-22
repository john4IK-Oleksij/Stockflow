"""Tests for FIFO StockBatch COGS, immutable AuditLog, and Analytics/KPI endpoints."""

from __future__ import annotations

from decimal import Decimal

import pytest

from apps.audit.models import AuditLog
from apps.catalog.models import Product
from apps.inventory.models import StockBatch
from apps.inventory.services import InventoryService
from apps.organizations.models import Membership
from apps.organizations.services import add_member
from apps.procurement.models import PurchaseOrder, PurchaseOrderItem, Supplier
from apps.procurement.services import ProcurementService
from apps.warehouses.models import Warehouse


@pytest.mark.django_db
def test_fifo_batch_consumption_and_exact_cogs(create_user, org_factory) -> None:
    owner = create_user(email="fifo@test.io")
    org = org_factory(creator=owner, name="FIFO Org", slug="fifo-org")
    wh = Warehouse.objects.create(organization=org, code="WH-1", name="Main")
    prod = Product.objects.create(organization=org, sku="FIFO-1", name="Coffee Beans", unit="kg")

    # Receive 10 units @ 100 UAH
    InventoryService.receive_stock(
        org=org,
        product=prod,
        target_warehouse=wh,
        quantity=Decimal("10.000"),
        unit_cost=Decimal("100.00"),
        user=owner,
    )
    # Receive 10 units @ 150 UAH
    InventoryService.receive_stock(
        org=org,
        product=prod,
        target_warehouse=wh,
        quantity=Decimal("10.000"),
        unit_cost=Decimal("150.00"),
        user=owner,
    )

    # Write off 12 units -> COGS = 10*100 + 2*150 = 1300 UAH (weighted unit_cost = 1300/12 = 108.33)
    out_mv = InventoryService.write_off_stock(
        org=org,
        product=prod,
        source_warehouse=wh,
        quantity=Decimal("12.000"),
        user=owner,
    )
    assert out_mv.unit_cost == Decimal("108.33")

    batches = list(
        StockBatch.objects.for_org(org)
        .filter(product=prod, warehouse=wh)
        .order_by("received_at", "id")
    )
    assert len(batches) == 2
    assert batches[0].remaining_quantity == Decimal("0.000")
    assert batches[1].remaining_quantity == Decimal("8.000")
    assert batches[1].unit_cost == Decimal("150.00")


@pytest.mark.django_db
def test_audit_log_records_po_transitions_and_stock_adjustments_and_rbac(
    create_user,
    org_factory,
    auth_client,
) -> None:
    owner = create_user(email="audit_owner@test.io")
    viewer = create_user(email="audit_viewer@test.io")
    org = org_factory(creator=owner, name="Audit Org", slug="audit-org")
    add_member(organization=org, user=viewer, role=Membership.Role.VIEWER)

    supplier = Supplier.objects.create(organization=org, name="Audit Supplier")
    wh = Warehouse.objects.create(organization=org, code="WH-A", name="Main")
    prod = Product.objects.create(organization=org, sku="AUD-1", name="Item")

    po = PurchaseOrder.objects.create(
        organization=org,
        supplier=supplier,
        warehouse=wh,
        order_number="PO-AUD-1",
        created_by=owner,
    )
    PurchaseOrderItem.objects.create(
        purchase_order=po,
        product=prod,
        quantity=Decimal("5.000"),
        unit_cost=Decimal("100.00"),
    )

    ProcurementService.approve_order(po=po, actor=owner)
    ProcurementService.mark_ordered(po=po, actor=owner)
    ProcurementService.receive_order(po=po, user=owner)
    InventoryService.adjust_stock(
        org=org,
        product=prod,
        warehouse=wh,
        new_quantity=Decimal("4.000"),
        user=owner,
    )

    actions = set(AuditLog.objects.for_org(org).values_list("action", flat=True))
    assert {"PO_APPROVED", "PO_ORDERED", "PO_RECEIVED", "STOCK_ADJUSTED"}.issubset(actions)

    # Viewer cannot read audit logs -> 403
    viewer_client = auth_client(viewer, org=org)
    assert viewer_client.get("/api/v1/audit/logs/").status_code == 403

    # Owner can read audit logs -> 200
    owner_client = auth_client(owner, org=org)
    resp = owner_client.get("/api/v1/audit/logs/")
    assert resp.status_code == 200
    assert resp.data["count"] >= 4


@pytest.mark.django_db
def test_analytics_endpoints_math_and_tenant_isolation(
    create_user,
    org_factory,
    auth_client,
) -> None:
    owner_a = create_user(email="an_a@test.io")
    owner_b = create_user(email="an_b@test.io")
    org_a = org_factory(creator=owner_a, name="Org A", slug="an-org-a")
    org_b = org_factory(creator=owner_b, name="Org B", slug="an-org-b")

    wh_a = Warehouse.objects.create(organization=org_a, code="WH-A", name="Warehouse A")
    prod_a = Product.objects.create(
        organization=org_a,
        sku="A-1",
        name="Item A",
        min_stock_level=Decimal("10.000"),
    )
    InventoryService.receive_stock(
        org=org_a,
        product=prod_a,
        target_warehouse=wh_a,
        quantity=Decimal("10.000"),
        unit_cost=Decimal("100.00"),
        user=owner_a,
    )
    InventoryService.write_off_stock(
        org=org_a,
        product=prod_a,
        source_warehouse=wh_a,
        quantity=Decimal("3.000"),
        user=owner_a,
    )

    # Org B has separate stock that must NOT leak into Org A's analytics
    wh_b = Warehouse.objects.create(organization=org_b, code="WH-B", name="Warehouse B")
    prod_b = Product.objects.create(organization=org_b, sku="B-1", name="Item B")
    InventoryService.receive_stock(
        org=org_b,
        product=prod_b,
        target_warehouse=wh_b,
        quantity=Decimal("100.000"),
        unit_cost=Decimal("999.00"),
        user=owner_b,
    )

    client_a = auth_client(owner_a, org=org_a)

    # 1. Summary: 7 units remaining @ 100 = 700.00 UAH, 1 low-stock SKU (7 <= 10)
    summary = client_a.get("/api/v1/analytics/summary/")
    assert summary.status_code == 200
    assert summary.data["active_skus"] == 1
    assert summary.data["low_stock_skus"] == 1
    assert summary.data["total_stock_units"] == "7.000"
    assert summary.data["total_valuation"] == "700.00"

    # 2. Low-stock: deficit = 10 - 7 = 3.000
    low = client_a.get("/api/v1/analytics/low-stock/")
    assert low.status_code == 200
    assert len(low.data) == 1
    assert low.data[0]["sku"] == "A-1"
    assert low.data[0]["deficit"] == "3.000"

    # 3. Top-moving: 3.000 OUT
    top = client_a.get("/api/v1/analytics/top-moving/?days=30")
    assert top.status_code == 200
    assert len(top.data) == 1
    assert top.data[0]["total_out"] == "3.000"

    # 4. Valuation by warehouse: WH-A = 700.00
    val = client_a.get("/api/v1/analytics/valuation-by-warehouse/")
    assert val.status_code == 200
    assert len(val.data) == 1
    assert val.data[0]["code"] == "WH-A"
    assert val.data[0]["total_valuation"] == "700.00"
