"""Shared pytest fixtures for StockFlow test suite."""

from __future__ import annotations

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import CustomUser
from apps.organizations.models import Organization
from apps.organizations.services import create_organization


@pytest.fixture
def api_client() -> APIClient:
    return APIClient()


@pytest.fixture
def create_user(db: None):
    def _create_user(
        email: str = "user@example.com",
        password: str = "StrongPass123!",
        full_name: str = "Test User",
        is_active: bool = True,
    ) -> CustomUser:
        return CustomUser.objects.create_user(
            email=email,
            password=password,
            full_name=full_name,
            is_active=is_active,
        )

    return _create_user


@pytest.fixture
def auth_client(api_client: APIClient):
    def _auth_client(user: CustomUser, org: Organization | None = None) -> APIClient:
        client = APIClient()
        refresh = RefreshToken.for_user(user)
        refresh["token_version"] = user.token_version
        access = refresh.access_token
        access["token_version"] = user.token_version
        headers = {"HTTP_AUTHORIZATION": f"Bearer {access}"}
        if org is not None:
            headers["HTTP_X_ORGANIZATION_ID"] = str(org.id)
        client.credentials(**headers)
        return client

    return _auth_client


@pytest.fixture
def org_factory(db: None):
    def _create_org(
        creator: CustomUser,
        name: str = "Acme Corp",
        slug: str = "acme-corp",
        currency: str = "UAH",
    ) -> Organization:
        return create_organization(
            creator=creator,
            name=name,
            slug=slug,
            currency=currency,
        )

    return _create_org
