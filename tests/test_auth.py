"""Tests for CustomUser registration, JWT auth, rotation, logout, and token revocation."""

from __future__ import annotations

import pytest
from django.contrib.admin.sites import AdminSite
from django.test import RequestFactory
from rest_framework.test import APIClient

from apps.accounts.admin import CustomUserAdmin
from apps.accounts.models import CustomUser


@pytest.mark.django_db
def test_register_and_login_with_email(api_client: APIClient) -> None:
    register_resp = api_client.post(
        "/api/v1/auth/register/",
        {
            "email": "Alice@Example.com",
            "password": "StrongPassword123!",
            "full_name": "Alice Smith",
            # Attempt mass assignment of privileged fields:
            "is_staff": True,
            "is_superuser": True,
        },
        format="json",
    )
    assert register_resp.status_code == 201
    assert register_resp.data["email"] == "alice@example.com"

    user = CustomUser.objects.get(email="alice@example.com")
    assert user.is_staff is False
    assert user.is_superuser is False

    token_resp = api_client.post(
        "/api/v1/auth/token/",
        {"email": "alice@example.com", "password": "StrongPassword123!"},
        format="json",
    )
    assert token_resp.status_code == 200
    assert "access" in token_resp.data
    assert "refresh" in token_resp.data


@pytest.mark.django_db
def test_me_endpoint_returns_profile_and_memberships(
    create_user,
    org_factory,
    auth_client,
) -> None:
    user = create_user(email="owner@test.io")
    org = org_factory(creator=user, name="Wine Bar", slug="wine-bar")
    client = auth_client(user)

    resp = client.get("/api/v1/auth/me/")
    assert resp.status_code == 200
    assert resp.data["email"] == "owner@test.io"
    assert len(resp.data["memberships"]) == 1
    assert resp.data["memberships"][0]["organization_id"] == str(org.id)
    assert resp.data["memberships"][0]["role"] == "OWNER"


@pytest.mark.django_db
def test_logout_blacklists_refresh_token(api_client: APIClient, create_user) -> None:
    create_user(email="logout@test.io", password="StrongPassword123!")
    login_resp = api_client.post(
        "/api/v1/auth/token/",
        {"email": "logout@test.io", "password": "StrongPassword123!"},
        format="json",
    )
    access = login_resp.data["access"]
    refresh = login_resp.data["refresh"]

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    logout_resp = api_client.post(
        "/api/v1/auth/logout/",
        {"refresh": refresh},
        format="json",
    )
    assert logout_resp.status_code == 204

    # Attempting to refresh with blacklisted token must fail
    api_client.credentials()
    refresh_resp = api_client.post(
        "/api/v1/auth/token/refresh/",
        {"refresh": refresh},
        format="json",
    )
    assert refresh_resp.status_code == 401


@pytest.mark.django_db
def test_password_change_revokes_existing_access_and_refresh_tokens(
    api_client: APIClient,
    create_user,
) -> None:
    create_user(email="pw@test.io", password="OldPassword123!")
    login_resp = api_client.post(
        "/api/v1/auth/token/",
        {"email": "pw@test.io", "password": "OldPassword123!"},
        format="json",
    )
    access = login_resp.data["access"]
    refresh = login_resp.data["refresh"]

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    change_resp = api_client.post(
        "/api/v1/auth/change-password/",
        {
            "current_password": "OldPassword123!",
            "new_password": "NewStrongPassword456!",
        },
        format="json",
    )
    assert change_resp.status_code == 204

    # Old access token must be rejected immediately (token_version mismatch)
    me_resp = api_client.get("/api/v1/auth/me/")
    assert me_resp.status_code == 401

    # Old refresh token must also be rejected
    api_client.credentials()
    refresh_resp = api_client.post(
        "/api/v1/auth/token/refresh/",
        {"refresh": refresh},
        format="json",
    )
    assert refresh_resp.status_code == 401


@pytest.mark.django_db
@pytest.mark.parametrize("change_password", [True, False])
def test_admin_password_change_or_deactivation_revokes_tokens(
    create_user,
    change_password: bool,
) -> None:
    user = create_user(email=f"admin-revoke-{change_password}@test.io")
    previous_version = user.token_version
    if change_password:
        user.set_password("AnotherStrongPassword456!")
    else:
        user.is_active = False

    user_admin = CustomUserAdmin(CustomUser, AdminSite())
    user_admin.save_model(RequestFactory().post("/admin/accounts/customuser/"), user, None, True)

    user.refresh_from_db()
    assert user.token_version == previous_version + 1
