"""Tests for async Celery ExportJob, daily low-stock digest, and tenant isolation."""

from __future__ import annotations

from decimal import Decimal
from io import BytesIO
from zipfile import ZipFile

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
    assert "file_content" not in resp.data
    job_id = resp.data["id"]

    download = client_a.get(f"/api/v1/analytics/exports/{job_id}/download/")
    assert download.status_code == 200
    assert b"EXP-1" in download.content

    # Org A can poll its own job -> 200
    assert client_a.get(f"/api/v1/analytics/exports/{job_id}/").status_code == 200

    # Org B cannot poll Org A's export job -> 404
    assert client_b.get(f"/api/v1/analytics/exports/{job_id}/").status_code == 404
    assert client_b.get(f"/api/v1/analytics/exports/{job_id}/download/").status_code == 404


@pytest.mark.django_db
def test_xlsx_export_is_a_valid_workbook_and_csv_cells_are_formula_safe(
    create_user,
    org_factory,
    auth_client,
) -> None:
    owner = create_user(email="xlsx_export@test.io")
    org = org_factory(creator=owner, name="XLSX Org", slug="xlsx-org")
    wh = Warehouse.objects.create(organization=org, code="WH-X", name="=HYPERLINK(1)")
    product = Product.objects.create(
        organization=org,
        sku="=2+2",
        name="+SUM(1,1)",
    )
    InventoryService.receive_stock(
        org=org,
        product=product,
        target_warehouse=wh,
        quantity=Decimal("1.000"),
        unit_cost=Decimal("1.00"),
        user=owner,
    )
    client = auth_client(owner, org=org)

    csv_job = client.post("/api/v1/analytics/exports/", {"format": "csv"}, format="json").data
    csv_download = client.get(f"/api/v1/analytics/exports/{csv_job['id']}/download/")
    assert csv_download.status_code == 200
    assert b"'=2+2" in csv_download.content
    assert b"'+SUM" in csv_download.content

    xlsx_job = client.post("/api/v1/analytics/exports/", {"format": "xlsx"}, format="json").data
    xlsx_download = client.get(f"/api/v1/analytics/exports/{xlsx_job['id']}/download/")
    assert xlsx_download.status_code == 200
    assert xlsx_download["Content-Type"].startswith(
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    with ZipFile(BytesIO(xlsx_download.content)) as workbook:
        sheet = workbook.read("xl/worksheets/sheet1.xml")
    assert b"=2+2" in sheet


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
