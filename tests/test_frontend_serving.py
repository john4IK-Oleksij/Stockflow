"""Tests for serving the StockFlow SaaS dashboard shell from root URL /."""

from __future__ import annotations

import pytest
from django.test import Client


@pytest.mark.django_db
def test_root_url_serves_polish_default_dashboard_shell() -> None:
    client = Client()
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.content.decode("utf-8")
    assert 'lang="pl"' in body
    assert "StockFlow" in body
    assert "/static/css/main.css" in body
    assert "/static/js/app.js" in body
