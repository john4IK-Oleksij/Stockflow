"""Tests for InventoryService, StockMovement ledger, Idempotency-Key, and RBAC."""

from __future__ import annotations

from decimal import Decimal

import pytest

from apps.catalog.models import Product
from apps.inventory.models import StockBatch, StockMovement
from apps.organizations.models import Membership
from apps.organizations.services import add_member
from apps.warehouses.models import StockBalance, Warehouse


@pytest.mark.django_db
def test_receive_write_off_and_insufficient_stock_409(
    create_user,
    org_factory,
    auth_client,
) -> None:
    owner = create_user(email="inv_owner@test.io")
    org = org_factory(creator=owner, name="Inv Org", slug="inv-org")
    wh = Warehouse.objects.create(organization=org, code="WH-1", name="Main")
    prod = Product.objects.create(
        organization=org,
        sku="WINE-100",
        name="Merlot",
        default_cost_price=Decimal("250.00"),
    )

    client = auth_client(owner, org=org)

    # 1. Receive 10 pcs
    in_resp = client.post(
        "/api/v1/inventory/movements/",
        {
            "movement_type": "IN",
            "product": str(prod.id),
            "target_warehouse": str(wh.id),
            "quantity": "10.000",
            "unit_cost": "240.00",
        },
        format="json",
    )
    assert in_resp.status_code == 201
    balance = StockBalance.objects.get(organization=org, warehouse=wh, product=prod)
    assert balance.quantity == Decimal("10.000")

    # 2. Write off 4 pcs -> balance 6
    out_resp = client.post(
        "/api/v1/inventory/movements/",
        {
            "movement_type": "OUT",
            "product": str(prod.id),
            "source_warehouse": str(wh.id),
            "quantity": "4.000",
        },
        format="json",
    )
    assert out_resp.status_code == 201
    balance.refresh_from_db()
    assert balance.quantity == Decimal("6.000")

    # 3. Write off 10 pcs (exceeds 6) -> 409 Conflict & DB unchanged
    fail_resp = client.post(
        "/api/v1/inventory/movements/",
        {
            "movement_type": "OUT",
            "product": str(prod.id),
            "source_warehouse": str(wh.id),
            "quantity": "10.000",
        },
        format="json",
    )
    assert fail_resp.status_code == 409
    balance.refresh_from_db()
    assert balance.quantity == Decimal("6.000")
    assert StockMovement.objects.for_org(org).count() == 2


@pytest.mark.django_db
def test_transfer_and_adjustment(create_user, org_factory, auth_client) -> None:
    owner = create_user(email="tr_owner@test.io")
    org = org_factory(creator=owner, name="TR Org", slug="tr-org")
    wh_a = Warehouse.objects.create(organization=org, code="WH-A", name="Cellar")
    wh_b = Warehouse.objects.create(organization=org, code="WH-B", name="Bar")
    prod = Product.objects.create(organization=org, sku="BEANS-1", name="Arabica", unit="kg")

    client = auth_client(owner, org=org)

    # Receive 20 kg in WH-A
    assert (
        client.post(
            "/api/v1/inventory/movements/",
            {
                "movement_type": "IN",
                "product": str(prod.id),
                "target_warehouse": str(wh_a.id),
                "quantity": "20.000",
                "unit_cost": "500.00",
            },
            format="json",
        ).status_code
        == 201
    )

    # Transfer 7.5 kg from WH-A to WH-B
    tr_resp = client.post(
        "/api/v1/inventory/movements/",
        {
            "movement_type": "TRANSFER",
            "product": str(prod.id),
            "source_warehouse": str(wh_a.id),
            "target_warehouse": str(wh_b.id),
            "quantity": "7.500",
        },
        format="json",
    )
    assert tr_resp.status_code == 201
    assert StockBalance.objects.get(warehouse=wh_a, product=prod).quantity == Decimal("12.500")
    assert StockBalance.objects.get(warehouse=wh_b, product=prod).quantity == Decimal("7.500")

    # Transfer exceeding WH-A balance -> 409 Conflict
    tr_fail = client.post(
        "/api/v1/inventory/movements/",
        {
            "movement_type": "TRANSFER",
            "product": str(prod.id),
            "source_warehouse": str(wh_a.id),
            "target_warehouse": str(wh_b.id),
            "quantity": "99.000",
        },
        format="json",
    )
    assert tr_fail.status_code == 409

    # Adjustment on WH-B to 5.000 kg
    adj_resp = client.post(
        "/api/v1/inventory/movements/",
        {
            "movement_type": "ADJUSTMENT",
            "product": str(prod.id),
            "warehouse": str(wh_b.id),
            "new_quantity": "5.000",
            "note": "Monthly inventory count",
        },
        format="json",
    )
    assert adj_resp.status_code == 201
    assert StockBalance.objects.get(warehouse=wh_b, product=prod).quantity == Decimal("5.000")


@pytest.mark.django_db
def test_idempotency_replay_and_payload_mismatch_422(
    create_user,
    org_factory,
    auth_client,
) -> None:
    owner = create_user(email="idem@test.io")
    org = org_factory(creator=owner, name="Idem Org", slug="idem-org")
    wh = Warehouse.objects.create(organization=org, code="WH-I", name="Main")
    prod = Product.objects.create(organization=org, sku="IDEM-1", name="Item")

    client = auth_client(owner, org=org)
    payload = {
        "movement_type": "IN",
        "product": str(prod.id),
        "target_warehouse": str(wh.id),
        "quantity": "5.000",
        "unit_cost": "100.00",
    }

    # First call
    r1 = client.post(
        "/api/v1/inventory/movements/",
        payload,
        format="json",
        HTTP_IDEMPOTENCY_KEY="req-abc-123",
    )
    assert r1.status_code == 201
    assert "Idempotent-Replayed" not in r1

    # Exact retry -> replayed, stock NOT incremented twice
    r2 = client.post(
        "/api/v1/inventory/movements/",
        payload,
        format="json",
        HTTP_IDEMPOTENCY_KEY="req-abc-123",
    )
    assert r2.status_code == 201
    assert r2["Idempotent-Replayed"] == "true"
    assert r2.data["id"] == r1.data["id"]
    assert StockBalance.objects.get(warehouse=wh, product=prod).quantity == Decimal("5.000")

    # Same key with different quantity -> 422 Unprocessable Entity
    bad_payload = {**payload, "quantity": "99.000"}
    r3 = client.post(
        "/api/v1/inventory/movements/",
        bad_payload,
        format="json",
        HTTP_IDEMPOTENCY_KEY="req-abc-123",
    )
    assert r3.status_code == 422


@pytest.mark.django_db
def test_stock_movement_is_immutable_and_rbac_enforced(
    create_user,
    org_factory,
    auth_client,
) -> None:
    owner = create_user(email="imm_owner@test.io")
    viewer = create_user(email="imm_viewer@test.io")
    org = org_factory(creator=owner, name="Imm Org", slug="imm-org")
    add_member(organization=org, user=viewer, role=Membership.Role.VIEWER)

    wh = Warehouse.objects.create(organization=org, code="WH-1", name="Main")
    prod = Product.objects.create(organization=org, sku="IMM-1", name="Item")

    owner_client = auth_client(owner, org=org)
    viewer_client = auth_client(viewer, org=org)

    # Viewer cannot create movement -> 403
    assert (
        viewer_client.post(
            "/api/v1/inventory/movements/",
            {
                "movement_type": "IN",
                "product": str(prod.id),
                "target_warehouse": str(wh.id),
                "quantity": "1.000",
            },
            format="json",
        ).status_code
        == 403
    )

    # Owner creates movement
    r = owner_client.post(
        "/api/v1/inventory/movements/",
        {
            "movement_type": "IN",
            "product": str(prod.id),
            "target_warehouse": str(wh.id),
            "quantity": "3.000",
        },
        format="json",
    )
    assert r.status_code == 201
    movement_id = r.data["id"]

    # Viewer can read movement
    assert viewer_client.get(f"/api/v1/inventory/movements/{movement_id}/").status_code == 200

    # Movement cannot be updated or deleted -> 405
    assert (
        owner_client.patch(
            f"/api/v1/inventory/movements/{movement_id}/",
            {"note": "Tampered"},
            format="json",
        ).status_code
        == 405
    )
    assert owner_client.delete(f"/api/v1/inventory/movements/{movement_id}/").status_code == 405


@pytest.mark.django_db
def test_cross_tenant_fk_injection_in_movement_returns_400(
    create_user,
    org_factory,
    auth_client,
) -> None:
    owner_a = create_user(email="m_fk_a@test.io")
    owner_b = create_user(email="m_fk_b@test.io")
    org_a = org_factory(creator=owner_a, name="Org A", slug="m-fk-a")
    org_b = org_factory(creator=owner_b, name="Org B", slug="m-fk-b")

    wh_a = Warehouse.objects.create(organization=org_a, code="WH-A", name="WH A")
    prod_b = Product.objects.create(organization=org_b, sku="B-1", name="Org B Prod")

    client_a = auth_client(owner_a, org=org_a)
    resp = client_a.post(
        "/api/v1/inventory/movements/",
        {
            "movement_type": "IN",
            "product": str(prod_b.id),
            "target_warehouse": str(wh_a.id),
            "quantity": "5.000",
        },
        format="json",
    )
    assert resp.status_code == 400


@pytest.mark.django_db
def test_fifo_batch_mismatch_rejects_movement_without_changing_balance(
    create_user,
    org_factory,
    auth_client,
) -> None:
    owner = create_user(email="fifo_mismatch@test.io")
    org = org_factory(creator=owner, name="FIFO Mismatch", slug="fifo-mismatch")
    warehouse = Warehouse.objects.create(organization=org, code="WH-F", name="Main")
    product = Product.objects.create(organization=org, sku="FIFO-1", name="Tracked Item")
    client = auth_client(owner, org=org)
    received = client.post(
        "/api/v1/inventory/movements/",
        {
            "movement_type": "IN",
            "product": str(product.id),
            "target_warehouse": str(warehouse.id),
            "quantity": "2.000",
            "unit_cost": "10.00",
        },
        format="json",
    )
    assert received.status_code == 201
    StockBatch.objects.filter(source_movement_id=received.data["id"]).update(
        remaining_quantity=Decimal("0.000")
    )

    response = client.post(
        "/api/v1/inventory/movements/",
        {
            "movement_type": "OUT",
            "product": str(product.id),
            "source_warehouse": str(warehouse.id),
            "quantity": "1.000",
        },
        format="json",
    )
    assert response.status_code == 409
    assert StockBalance.objects.get(
        organization=org, warehouse=warehouse, product=product
    ).quantity == Decimal("2.000")
    assert StockMovement.objects.for_org(org).count() == 1
