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


@pytest.mark.django_db
def test_error_pages_render_bilingual_html_with_warehouse_image() -> None:
    client = Client()
    for code in (404, 409, 500):
        resp = client.get(f"/error/{code}/")
        assert resp.status_code == code
        body = resp.content.decode("utf-8")
        assert "destroyed_warehouse.jpg" in body
        assert f'data-error-code="{code}"' in body
        assert "/static/js/error.js" in body
