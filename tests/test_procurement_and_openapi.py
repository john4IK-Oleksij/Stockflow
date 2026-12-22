"""Tests for Procurement state machine, OpenAPI/Swagger, and N+1 query limits."""

from __future__ import annotations

from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.catalog.models import Product
from apps.inventory.models import StockMovement
from apps.organizations.models import Membership
from apps.organizations.services import add_member
from apps.procurement.models import PurchaseOrder, PurchaseOrderItem, Supplier
from apps.warehouses.models import StockBalance, Warehouse


@pytest.mark.django_db
def test_full_purchase_order_lifecycle_and_stock_receipt(
    create_user,
    org_factory,
    auth_client,
) -> None:
    owner = create_user(email="po_owner@test.io")
    org = org_factory(creator=owner, name="PO Org", slug="po-org")
    supplier = Supplier.objects.create(organization=org, name="Best Wine Importer")
    wh = Warehouse.objects.create(organization=org, code="CELLAR", name="Cellar")
    prod = Product.objects.create(
        organization=org,
        sku="WINE-PO-1",
        name="Chardonnay",
        default_cost_price=Decimal("300.00"),
    )

    client = auth_client(owner, org=org)

    # 1. Create DRAFT PO with nested items
    create_resp = client.post(
        "/api/v1/procurement/orders/",
        {
            "order_number": "PO-2026-0001",
            "supplier": str(supplier.id),
            "warehouse": str(wh.id),
            "items": [
                {"product": str(prod.id), "quantity": "12.000", "unit_cost": "280.00"},
            ],
        },
        format="json",
    )
    assert create_resp.status_code == 201
    po_id = create_resp.data["id"]
    assert create_resp.data["status"] == "DRAFT"

    # Cannot receive directly from DRAFT -> 409
    assert client.post(f"/api/v1/procurement/orders/{po_id}/receive/").status_code == 409

    # 2. Approve: DRAFT -> APPROVED
    approve_resp = client.post(f"/api/v1/procurement/orders/{po_id}/approve/")
    assert approve_resp.status_code == 200
    assert approve_resp.data["status"] == "APPROVED"

    # Cannot edit PO once APPROVED -> 409
    assert (
        client.patch(
            f"/api/v1/procurement/orders/{po_id}/",
            {"notes": "Too late"},
            format="json",
        ).status_code
        == 409
    )

    # 3. Mark ordered: APPROVED -> ORDERED
    order_resp = client.post(f"/api/v1/procurement/orders/{po_id}/order/")
    assert order_resp.status_code == 200
    assert order_resp.data["status"] == "ORDERED"

    # 4. Receive: ORDERED -> RECEIVED + atomic stock IN
    receive_resp = client.post(f"/api/v1/procurement/orders/{po_id}/receive/")
    assert receive_resp.status_code == 200
    assert receive_resp.data["status"] == "RECEIVED"
    assert receive_resp.data["received_at"] is not None

    balance = StockBalance.objects.get(organization=org, warehouse=wh, product=prod)
    assert balance.quantity == Decimal("12.000")

    movement = StockMovement.objects.get(
        organization=org,
        reference_type="PURCHASE_ORDER",
        reference_id=po_id,
    )
    assert movement.movement_type == StockMovement.MovementType.IN
    assert movement.quantity == Decimal("12.000")
    assert movement.unit_cost == Decimal("280.00")

    # Terminal state: receiving or cancelling again returns 409
    assert client.post(f"/api/v1/procurement/orders/{po_id}/receive/").status_code == 409
    assert client.post(f"/api/v1/procurement/orders/{po_id}/cancel/").status_code == 409


@pytest.mark.django_db
def test_procurement_cross_tenant_fk_and_viewer_rbac(
    create_user,
    org_factory,
    auth_client,
) -> None:
    owner_a = create_user(email="po_a@test.io")
    viewer_a = create_user(email="po_viewer@test.io")
    owner_b = create_user(email="po_b@test.io")
    org_a = org_factory(creator=owner_a, name="Org A", slug="po-org-a")
    org_b = org_factory(creator=owner_b, name="Org B", slug="po-org-b")
    add_member(organization=org_a, user=viewer_a, role=Membership.Role.VIEWER)

    wh_a = Warehouse.objects.create(organization=org_a, code="WH-A", name="WH A")
    supplier_b = Supplier.objects.create(organization=org_b, name="Org B Supplier")

    # Cross-tenant supplier injection -> 400
    client_a = auth_client(owner_a, org=org_a)
    resp = client_a.post(
        "/api/v1/procurement/orders/",
        {
            "order_number": "PO-INJ-1",
            "supplier": str(supplier_b.id),
            "warehouse": str(wh_a.id),
        },
        format="json",
    )
    assert resp.status_code == 400

    # Viewer cannot create supplier -> 403
    viewer_client = auth_client(viewer_a, org=org_a)
    assert (
        viewer_client.post(
            "/api/v1/procurement/suppliers/",
            {"name": "Sneaky Supplier"},
            format="json",
        ).status_code
        == 403
    )


@pytest.mark.django_db
def test_procurement_orders_n_plus_1_protection(
    create_user,
    org_factory,
    auth_client,
    django_assert_max_num_queries,
) -> None:
    owner = create_user(email="po_perf@test.io")
    org = org_factory(creator=owner, name="PO Perf", slug="po-perf")
    supplier = Supplier.objects.create(organization=org, name="Perf Supplier")
    wh = Warehouse.objects.create(organization=org, code="WH-P", name="Perf WH")
    prod = Product.objects.create(organization=org, sku="P-1", name="Item 1")

    for i in range(20):
        po = PurchaseOrder.objects.create(
            organization=org,
            supplier=supplier,
            warehouse=wh,
            order_number=f"PO-2026-{i:04d}",
            created_by=owner,
        )
        PurchaseOrderItem.objects.create(
            purchase_order=po,
            product=prod,
            quantity=Decimal("5.000"),
            unit_cost=Decimal("100.00"),
        )

    client = auth_client(owner, org=org)
    # Constant O(1) queries (auth + membership + count + orders + prefetched items = 5)
    with django_assert_max_num_queries(6):
        resp = client.get("/api/v1/procurement/orders/")
    assert resp.status_code == 200
    assert resp.data["count"] == 20
    assert len(resp.data["results"][0]["items"]) == 1


@pytest.mark.django_db
def test_openapi_schema_and_swagger_ui_render(api_client: APIClient) -> None:
    assert api_client.get("/api/schema/").status_code == 200
    assert api_client.get("/api/docs/").status_code == 200
    assert api_client.get("/api/redoc/").status_code == 200
