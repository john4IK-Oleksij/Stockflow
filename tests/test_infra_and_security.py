"""Tests for /healthz/, seed_demo idempotency, and fail-closed production settings."""

from __future__ import annotations

import os
import subprocess
import sys

import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.accounts.models import CustomUser
from apps.organizations.models import Organization


@pytest.mark.django_db
def test_healthz_returns_200_ok(api_client: APIClient) -> None:
    resp = api_client.get("/healthz/")
    assert resp.status_code == 200
    assert resp.data == {"status": "ok", "database": "ok"}


@pytest.mark.django_db
def test_seed_demo_is_idempotent() -> None:
    call_command("seed_demo")
    call_command("seed_demo")

    assert Organization.objects.filter(slug__in=["wine-bar-lviv", "coffee-kyiv"]).count() == 2
    assert (
        CustomUser.objects.filter(
            email__in=["owner@winebar.demo", "manager@winebar.demo", "owner@coffee.demo"]
        ).count()
        == 3
    )


def test_production_settings_fail_closed_without_postgres() -> None:
    env = os.environ.copy()
    env["DJANGO_SETTINGS_MODULE"] = "config.settings.production"
    env["SECRET_KEY"] = "a" * 50
    env["DATABASE_URL"] = "sqlite:///db.sqlite3"
    env["ALLOWED_HOSTS"] = "api.stockflow.example"
    env["REDIS_URL"] = "redis://localhost:6379/0"

    result = subprocess.run(
        [sys.executable, "manage.py", "check"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "PostgreSQL" in result.stderr or "ImproperlyConfigured" in result.stderr


def test_production_settings_fail_closed_with_placeholder_secret() -> None:
    env = os.environ.copy()
    env["DJANGO_SETTINGS_MODULE"] = "config.settings.production"
    env["SECRET_KEY"] = "replace-with-a-strong-random-secret-key-in-production"
    env["DATABASE_URL"] = "postgres://postgres:postgres@localhost:5432/stockflow"
    env["ALLOWED_HOSTS"] = "api.stockflow.example"
    env["REDIS_URL"] = "redis://localhost:6379/0"

    result = subprocess.run(
        [sys.executable, "manage.py", "check"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "SECRET_KEY" in result.stderr or "ImproperlyConfigured" in result.stderr
