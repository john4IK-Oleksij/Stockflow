"""Tests for Organization multi-tenancy, X-Organization-ID, RBAC, IDOR, and last-OWNER."""

from __future__ import annotations

import pytest
from django.contrib.admin.sites import AdminSite
from django.test import RequestFactory

from apps.audit.models import AuditLog
from apps.organizations.admin import MembershipInline
from apps.organizations.models import Membership
from apps.organizations.services import add_member


def test_organization_admin_membership_inline_is_read_only() -> None:
    inline = MembershipInline(Membership, AdminSite())
    request = RequestFactory().get("/admin/organizations/organization/")
    assert set(inline.get_readonly_fields(request)) == {"user", "role", "is_active", "created_at"}
    assert inline.has_add_permission(request) is False
    assert inline.has_delete_permission(request) is False


@pytest.mark.django_db
def test_create_organization_assigns_creator_as_owner(create_user, auth_client) -> None:
    user = create_user(email="founder@test.io")
    client = auth_client(user)

    resp = client.post(
        "/api/v1/organizations/",
        {"name": "Coffee Roastery", "slug": "coffee-roastery", "currency": "UAH"},
        format="json",
    )
    assert resp.status_code == 201
    org_id = resp.data["id"]

    membership = Membership.objects.get(user=user, organization_id=org_id)
    assert membership.role == Membership.Role.OWNER
    assert membership.is_active is True


@pytest.mark.django_db
def test_missing_and_malformed_org_header_returns_400(create_user, auth_client) -> None:
    user = create_user(email="header@test.io")
    client = auth_client(user)

    # Missing X-Organization-ID
    resp_missing = client.get("/api/v1/organizations/current/")
    assert resp_missing.status_code == 400

    # Malformed UUID
    resp_malformed = client.get(
        "/api/v1/organizations/current/",
        HTTP_X_ORGANIZATION_ID="not-a-valid-uuid",
    )
    assert resp_malformed.status_code == 400


@pytest.mark.django_db
def test_cross_tenant_org_header_returns_403(create_user, org_factory, auth_client) -> None:
    owner_a = create_user(email="owner_a@test.io")
    owner_b = create_user(email="owner_b@test.io")
    org_factory(creator=owner_a, name="Org A", slug="org-a")
    org_b = org_factory(creator=owner_b, name="Org B", slug="org-b")

    # User A tries to access Org B via X-Organization-ID
    client_a = auth_client(owner_a, org=org_b)
    resp = client_a.get("/api/v1/organizations/current/")
    assert resp.status_code == 403


@pytest.mark.django_db
def test_cross_tenant_member_idor_returns_404(create_user, org_factory, auth_client) -> None:
    owner_a = create_user(email="idor_a@test.io")
    owner_b = create_user(email="idor_b@test.io")
    org_a = org_factory(creator=owner_a, name="Org A", slug="idor-org-a")
    org_b = org_factory(creator=owner_b, name="Org B", slug="idor-org-b")
    member_b = Membership.objects.get(user=owner_b, organization=org_b)

    # Owner A (authenticated in Org A) tries to PATCH Org B's member by UUID
    client_a = auth_client(owner_a, org=org_a)
    resp = client_a.patch(
        f"/api/v1/organizations/members/{member_b.id}/",
        {"role": "VIEWER"},
        format="json",
    )
    assert resp.status_code == 404


@pytest.mark.django_db
def test_viewer_cannot_update_org_or_add_members(create_user, org_factory, auth_client) -> None:
    owner = create_user(email="rbac_owner@test.io")
    viewer = create_user(email="rbac_viewer@test.io")
    other = create_user(email="rbac_other@test.io")
    org = org_factory(creator=owner, name="RBAC Org", slug="rbac-org")
    add_member(organization=org, user=viewer, role=Membership.Role.VIEWER)

    viewer_client = auth_client(viewer, org=org)

    # Viewer CAN read current org & members
    assert viewer_client.get("/api/v1/organizations/current/").status_code == 200
    assert viewer_client.get("/api/v1/organizations/members/").status_code == 200

    # Viewer CANNOT patch org or add members
    assert (
        viewer_client.patch(
            "/api/v1/organizations/current/",
            {"name": "Hacked Name"},
            format="json",
        ).status_code
        == 403
    )
    assert (
        viewer_client.post(
            "/api/v1/organizations/members/",
            {"email": other.email, "role": "MANAGER"},
            format="json",
        ).status_code
        == 403
    )


@pytest.mark.django_db
def test_cannot_demote_or_deactivate_last_owner(create_user, org_factory, auth_client) -> None:
    owner = create_user(email="last_owner@test.io")
    org = org_factory(creator=owner, name="Solo Org", slug="solo-org")
    owner_membership = Membership.objects.get(user=owner, organization=org)

    client = auth_client(owner, org=org)

    # Demote last OWNER -> 409 Conflict
    resp_demote = client.patch(
        f"/api/v1/organizations/members/{owner_membership.id}/",
        {"role": "MANAGER"},
        format="json",
    )
    assert resp_demote.status_code == 409

    # Deactivate last OWNER -> 409 Conflict
    resp_delete = client.delete(f"/api/v1/organizations/members/{owner_membership.id}/")
    assert resp_delete.status_code == 409


@pytest.mark.django_db
def test_role_demotion_revokes_target_user_tokens(create_user, org_factory, auth_client) -> None:
    owner = create_user(email="boss@test.io")
    manager = create_user(email="mgr@test.io")
    org = org_factory(creator=owner, name="Revoke Org", slug="revoke-org")
    mgr_membership = add_member(organization=org, user=manager, role=Membership.Role.MANAGER)

    mgr_client = auth_client(manager, org=org)
    assert mgr_client.get("/api/v1/organizations/current/").status_code == 200

    # Owner demotes manager to VIEWER
    owner_client = auth_client(owner, org=org)
    resp = owner_client.patch(
        f"/api/v1/organizations/members/{mgr_membership.id}/",
        {"role": "VIEWER"},
        format="json",
    )
    assert resp.status_code == 200
    assert AuditLog.objects.filter(
        organization=org,
        action="MEMBER_ROLE_CHANGED",
        entity_id=mgr_membership.id,
    ).exists()

    # Manager's old access token is now revoked (401)
    assert mgr_client.get("/api/v1/organizations/current/").status_code == 401


@pytest.mark.django_db
def test_owner_can_provision_new_employee_and_deactivated_hidden_by_default(
    create_user,
    org_factory,
    auth_client,
) -> None:
    owner = create_user(email="prov_owner@test.io")
    org = org_factory(creator=owner, name="Prov Org", slug="prov-org")
    owner_client = auth_client(owner, org=org)

    # Provision brand-new employee directly (creates CustomUser + Membership)
    create_resp = owner_client.post(
        "/api/v1/organizations/members/",
        {
            "email": "new.worker@test.io",
            "full_name": "New Worker",
            "password": "WorkerPassword123!",
            "role": "MANAGER",
        },
        format="json",
    )
    assert create_resp.status_code == 201
    member_id = create_resp.data["id"]
    assert AuditLog.objects.filter(
        organization=org,
        action="MEMBER_ADDED",
        entity_id=member_id,
    ).exists()

    # Default list shows 2 active members
    assert len(owner_client.get("/api/v1/organizations/members/").data) == 2

    # Deactivate worker -> disappears from default active list
    assert owner_client.delete(f"/api/v1/organizations/members/{member_id}/").status_code == 204
    active_list = owner_client.get("/api/v1/organizations/members/").data
    assert len(active_list) == 1
    assert active_list[0]["email"] == "prov_owner@test.io"
