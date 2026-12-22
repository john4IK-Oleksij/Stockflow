"""Tests for Product Catalog, Warehouses, StockBalances, Tenant Isolation, and N+1."""

from __future__ import annotations

from decimal import Decimal

import pytest

from apps.catalog.models import Category, Product
from apps.organizations.models import Membership
from apps.organizations.services import add_member
from apps.warehouses.models import StockBalance, Warehouse


@pytest.mark.django_db
def test_two_orgs_can_use_same_sku_and_same_org_cannot(
    create_user,
    org_factory,
    auth_client,
) -> None:
    owner_a = create_user(email="sku_a@test.io")
    owner_b = create_user(email="sku_b@test.io")
    org_a = org_factory(creator=owner_a, name="Org A", slug="sku-org-a")
    org_b = org_factory(creator=owner_b, name="Org B", slug="sku-org-b")

    client_a = auth_client(owner_a, org=org_a)
    client_b = auth_client(owner_b, org=org_b)

    payload = {"sku": "WINE-001", "name": "Cabernet", "unit": "pcs"}

    # Org A creates WINE-001 -> 201
    assert client_a.post("/api/v1/catalog/products/", payload, format="json").status_code == 201

    # Org B creates WINE-001 -> 201 (isolated!)
    assert client_b.post("/api/v1/catalog/products/", payload, format="json").status_code == 201

    # Org A tries duplicate WINE-001 -> 400
    dup_resp = client_a.post("/api/v1/catalog/products/", payload, format="json")
    assert dup_resp.status_code == 400


@pytest.mark.django_db
def test_cross_tenant_category_fk_injection_returns_400(
    create_user,
    org_factory,
    auth_client,
) -> None:
    owner_a = create_user(email="fk_a@test.io")
    owner_b = create_user(email="fk_b@test.io")
    org_a = org_factory(creator=owner_a, name="Org A", slug="fk-org-a")
    org_b = org_factory(creator=owner_b, name="Org B", slug="fk-org-b")

    cat_b = Category.objects.create(organization=org_b, name="Secret Org B Category")

    client_a = auth_client(owner_a, org=org_a)
    resp = client_a.post(
        "/api/v1/catalog/products/",
        {
            "sku": "INJECT-01",
            "name": "Injected Product",
            "category": str(cat_b.id),
        },
        format="json",
    )
    assert resp.status_code == 400


@pytest.mark.django_db
def test_cross_tenant_idor_on_catalog_and_warehouses_returns_404(
    create_user,
    org_factory,
    auth_client,
) -> None:
    owner_a = create_user(email="cw_idor_a@test.io")
    owner_b = create_user(email="cw_idor_b@test.io")
    org_a = org_factory(creator=owner_a, name="Org A", slug="cw-idor-a")
    org_b = org_factory(creator=owner_b, name="Org B", slug="cw-idor-b")

    prod_b = Product.objects.create(organization=org_b, sku="B-001", name="Org B Prod")
    wh_b = Warehouse.objects.create(organization=org_b, code="WH-B", name="Org B Warehouse")

    client_a = auth_client(owner_a, org=org_a)
    assert client_a.get(f"/api/v1/catalog/products/{prod_b.id}/").status_code == 404
    assert client_a.get(f"/api/v1/warehouses/{wh_b.id}/").status_code == 404


@pytest.mark.django_db
def test_viewer_read_only_and_manager_can_write(
    create_user,
    org_factory,
    auth_client,
) -> None:
    owner = create_user(email="cw_owner@test.io")
    manager = create_user(email="cw_mgr@test.io")
    viewer = create_user(email="cw_viewer@test.io")
    org = org_factory(creator=owner, name="RBAC CW", slug="rbac-cw")
    add_member(organization=org, user=manager, role=Membership.Role.MANAGER)
    add_member(organization=org, user=viewer, role=Membership.Role.VIEWER)

    viewer_client = auth_client(viewer, org=org)
    mgr_client = auth_client(manager, org=org)

    # Viewer cannot create category or warehouse
    assert (
        viewer_client.post(
            "/api/v1/catalog/categories/", {"name": "Wine"}, format="json"
        ).status_code
        == 403
    )
    assert (
        viewer_client.post(
            "/api/v1/warehouses/", {"name": "Main", "code": "MAIN"}, format="json"
        ).status_code
        == 403
    )

    # Manager CAN create category & warehouse
    cat_resp = mgr_client.post("/api/v1/catalog/categories/", {"name": "Wine"}, format="json")
    assert cat_resp.status_code == 201
    assert (
        mgr_client.post(
            "/api/v1/warehouses/", {"name": "Main", "code": "MAIN"}, format="json"
        ).status_code
        == 201
    )

    # Manager CANNOT delete category (OWNER only) -> 403
    cat_id = cat_resp.data["id"]
    assert mgr_client.delete(f"/api/v1/catalog/categories/{cat_id}/").status_code == 403

    # Owner CAN delete category -> 204
    owner_client = auth_client(owner, org=org)
    assert owner_client.delete(f"/api/v1/catalog/categories/{cat_id}/").status_code == 204

    # Viewer CAN read them
    assert viewer_client.get("/api/v1/catalog/categories/").status_code == 200
    assert viewer_client.get("/api/v1/warehouses/").status_code == 200


@pytest.mark.django_db
def test_numeric_hygiene_rejects_negative_nan_infinity(
    create_user,
    org_factory,
    auth_client,
) -> None:
    owner = create_user(email="num@test.io")
    org = org_factory(creator=owner, name="Num Org", slug="num-org")
    client = auth_client(owner, org=org)

    for bad_value in ["-1.000", "NaN", "Infinity", "-Infinity"]:
        resp = client.post(
            "/api/v1/catalog/products/",
            {
                "sku": f"BAD-{bad_value}",
                "name": "Bad Product",
                "min_stock_level": bad_value,
            },
            format="json",
        )
        assert resp.status_code == 400


@pytest.mark.django_db
def test_stock_balances_read_only_and_low_stock_filter(
    create_user,
    org_factory,
    auth_client,
) -> None:
    owner = create_user(email="bal@test.io")
    org = org_factory(creator=owner, name="Bal Org", slug="bal-org")
    wh = Warehouse.objects.create(organization=org, code="WH-1", name="Main")
    p_low = Product.objects.create(
        organization=org,
        sku="LOW-1",
        name="Low Stock Item",
        min_stock_level=Decimal("10.000"),
    )
    p_ok = Product.objects.create(
        organization=org,
        sku="OK-1",
        name="Healthy Stock Item",
        min_stock_level=Decimal("5.000"),
    )
    StockBalance.objects.create(
        organization=org, warehouse=wh, product=p_low, quantity=Decimal("3.000")
    )
    StockBalance.objects.create(
        organization=org, warehouse=wh, product=p_ok, quantity=Decimal("20.000")
    )

    client = auth_client(owner, org=org)

    # POST to balances is forbidden (405 Method Not Allowed)
    assert client.post("/api/v1/warehouses/balances/", {}, format="json").status_code == 405

    # low_stock=true returns only LOW-1
    resp = client.get("/api/v1/warehouses/balances/?low_stock=true")
    assert resp.status_code == 200
    assert resp.data["count"] == 1
    assert resp.data["results"][0]["product_sku"] == "LOW-1"


@pytest.mark.django_db
def test_product_list_n_plus_1_query_limit(
    create_user,
    org_factory,
    auth_client,
    django_assert_max_num_queries,
) -> None:
    owner = create_user(email="nplus1@test.io")
    org = org_factory(creator=owner, name="Perf Org", slug="perf-org")
    wh = Warehouse.objects.create(organization=org, code="WH-P", name="Perf WH")
    cat = Category.objects.create(organization=org, name="Perf Cat")

    for i in range(15):
        prod = Product.objects.create(
            organization=org,
            category=cat,
            sku=f"SKU-{i:03d}",
            name=f"Product {i}",
        )
        StockBalance.objects.create(
            organization=org,
            warehouse=wh,
            product=prod,
            quantity=Decimal("10.000"),
        )

    client = auth_client(owner, org=org)
    # Constant O(1) queries regardless of item count (auth + membership + count + list).
    with django_assert_max_num_queries(5):
        resp = client.get("/api/v1/catalog/products/")
    assert resp.status_code == 200
    assert resp.data["count"] == 15
    assert resp.data["results"][0]["total_stock"] == "10.000"
