"""Tests for async Celery ExportJob, daily low-stock digest, and tenant isolation."""

from __future__ import annotations

from decimal import Decimal

import pytest

from apps.analytics.tasks import send_daily_low_stock_digest
from apps.catalog.models import Product
from apps.inventory.services import InventoryService
from apps.warehouses.models import Warehouse


@pytest.mark.django_db
def test_async_csv_export_job_and_tenant_isolation(
    create_user,
    org_factory,
    auth_client,
) -> None:
    owner_a = create_user(email="exp_a@test.io")
    owner_b = create_user(email="exp_b@test.io")
    org_a = org_factory(creator=owner_a, name="Export Org A", slug="exp-org-a")
    org_b = org_factory(creator=owner_b, name="Export Org B", slug="exp-org-b")

    wh_a = Warehouse.objects.create(organization=org_a, code="WH-A", name="Main A")
    wh_b = Warehouse.objects.create(organization=org_b, code="WH-B", name="Main B")
    prod_a = Product.objects.create(organization=org_a, sku="EXP-1", name="Export Wine")
    InventoryService.receive_stock(
        org=org_a,
        product=prod_a,
        target_warehouse=wh_a,
        quantity=Decimal("15.000"),
        unit_cost=Decimal("200.00"),
        user=owner_a,
    )

    client_a = auth_client(owner_a, org=org_a)
    client_b = auth_client(owner_b, org=org_b)

    # Cross-tenant warehouse FK injection -> 400
    bad_resp = client_a.post(
        "/api/v1/analytics/exports/",
        {"format": "csv", "warehouse": str(wh_b.id)},
        format="json",
    )
    assert bad_resp.status_code == 400

    # Valid export job -> 202 (and COMPLETED immediately in eager test mode)
    resp = client_a.post(
        "/api/v1/analytics/exports/",
        {"format": "csv", "warehouse": str(wh_a.id)},
        format="json",
    )
    assert resp.status_code == 202
    assert resp.data["status"] == "COMPLETED"
    assert "EXP-1" in resp.data["file_content"]
    job_id = resp.data["id"]

    # Org A can poll its own job -> 200
    assert client_a.get(f"/api/v1/analytics/exports/{job_id}/").status_code == 200

    # Org B cannot poll Org A's export job -> 404
    assert client_b.get(f"/api/v1/analytics/exports/{job_id}/").status_code == 404


@pytest.mark.django_db
def test_daily_low_stock_digest_task(create_user, org_factory) -> None:
    owner = create_user(email="digest@test.io")
    org = org_factory(creator=owner, name="Digest Org", slug="digest-org")
    Product.objects.create(
        organization=org,
        sku="LOW-DIGEST",
        name="Low Stock SKU",
        min_stock_level=Decimal("10.000"),
    )

    alerts = send_daily_low_stock_digest()
    assert alerts >= 1
