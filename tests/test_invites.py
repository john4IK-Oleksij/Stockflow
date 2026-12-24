"""Tests for 15-minute OrganizationInvite links, PDF generator, and acceptance."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.organizations.email_service import build_invite_pdf_bytes
from apps.organizations.models import Membership, OrganizationInvite


def test_build_invite_pdf_bytes_produces_valid_pdf_header() -> None:
    pdf = build_invite_pdf_bytes(
        organization_name="Wine Vault Szczecin",
        email="worker@example.com",
        role="MANAGER",
        invite_url="https://szczecin-stockflow.up.railway.app/?invite=abc",
    )
    assert pdf.startswith(b"%PDF-")
    assert b"%%EOF" in pdf
    assert len(pdf) > 2000


@pytest.mark.django_db
def test_invite_create_accept_and_replay_rejection(
    create_user,
    org_factory,
    auth_client,
    api_client: APIClient,
) -> None:
    owner = create_user(email="inv_owner@test.io")
    org = org_factory(creator=owner, name="Invite Org", slug="invite-org")
    owner_client = auth_client(owner, org=org)

    # 1. Owner sends 15-min invite
    create_resp = owner_client.post(
        "/api/v1/organizations/invites/",
        {"email": "stefan@test.io", "full_name": "Stefan", "role": "MANAGER"},
        format="json",
    )
    assert create_resp.status_code == 201
    invite = OrganizationInvite.objects.get(email="stefan@test.io")
    assert invite.used_at is None

    # 2. Employee accepts invite and sets password
    accept_resp = api_client.post(
        "/api/v1/organizations/invites/accept/",
        {"token": invite.token, "password": "MyStrongPassword123!"},
        format="json",
    )
    assert accept_resp.status_code == 200
    assert "access" in accept_resp.data
    assert accept_resp.data["organization_id"] == str(org.id)
    assert Membership.objects.filter(
        user__email="stefan@test.io", organization=org, role=Membership.Role.MANAGER, is_active=True
    ).exists()

    # 3. Reusing the same one-time token must fail (400)
    replay_resp = api_client.post(
        "/api/v1/organizations/invites/accept/",
        {"token": invite.token, "password": "AnotherPassword123!"},
        format="json",
    )
    assert replay_resp.status_code == 400


@pytest.mark.django_db
def test_expired_invite_link_is_rejected(
    create_user,
    org_factory,
    api_client: APIClient,
) -> None:
    owner = create_user(email="exp_inv_owner@test.io")
    org = org_factory(creator=owner, name="Exp Inv Org", slug="exp-inv-org")
    invite = OrganizationInvite.objects.create(
        organization=org,
        invited_by=owner,
        email="late@test.io",
        role=Membership.Role.VIEWER,
        token="expired-token-123",
        expires_at=timezone.now() - timedelta(minutes=1),
    )

    resp = api_client.post(
        "/api/v1/organizations/invites/accept/",
        {"token": invite.token, "password": "MyStrongPassword123!"},
        format="json",
    )
    assert resp.status_code == 400


@pytest.mark.django_db
def test_existing_user_invite_requires_matching_authenticated_account(
    create_user,
    org_factory,
    auth_client,
    api_client: APIClient,
) -> None:
    owner = create_user(email="existing_inv_owner@test.io")
    employee = create_user(email="existing_employee@test.io", password="OldStrongPassword123!")
    org = org_factory(creator=owner, name="Existing Invite Org", slug="existing-invite-org")
    invite = OrganizationInvite.objects.create(
        organization=org,
        invited_by=owner,
        email=employee.email,
        role=Membership.Role.MANAGER,
        token="existing-user-invite-token",
        expires_at=timezone.now() + timedelta(minutes=15),
    )

    anonymous_response = api_client.post(
        "/api/v1/organizations/invites/accept/",
        {"token": invite.token, "password": "AttackerPassword123!"},
        format="json",
    )
    assert anonymous_response.status_code == 401
    employee.refresh_from_db()
    assert employee.check_password("OldStrongPassword123!")
    assert invite.used_at is None

    employee_client = auth_client(employee, org=org)
    accepted = employee_client.post(
        "/api/v1/organizations/invites/accept/",
        {"token": invite.token, "password": "IgnoredPassword123!"},
        format="json",
    )
    assert accepted.status_code == 200
    employee.refresh_from_db()
    assert employee.check_password("OldStrongPassword123!")
    assert Membership.objects.filter(user=employee, organization=org, is_active=True).exists()
