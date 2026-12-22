"""Custom HTML error handlers for StockFlow web routes (API routes stay JSON)."""

from __future__ import annotations

from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render

ALLOWED_PREVIEW_CODES = {400, 401, 403, 404, 405, 409, 422, 429, 500, 502, 503}


def render_error_page(request: HttpRequest, status_code: int) -> HttpResponse:
    """Render bilingual HTML error page for browser routes, JSON for /api/ routes."""
    if request.path.startswith("/api/"):
        return JsonResponse(
            {"detail": f"HTTP {status_code} error."},
            status=status_code,
        )
    return render(
        request,
        "error.html",
        {"error_code": status_code},
        status=status_code,
    )


def error_400(request: HttpRequest, exception: Exception | None = None) -> HttpResponse:
    return render_error_page(request, 400)


def error_403(request: HttpRequest, exception: Exception | None = None) -> HttpResponse:
    return render_error_page(request, 403)


def error_404(request: HttpRequest, exception: Exception | None = None) -> HttpResponse:
    return render_error_page(request, 404)


def error_500(request: HttpRequest) -> HttpResponse:
    return render_error_page(request, 500)


def error_preview(request: HttpRequest, code: int) -> HttpResponse:
    """Preview any supported error page at /error/<code>/."""
    safe_code = code if code in ALLOWED_PREVIEW_CODES else 404
    return render(
        request,
        "error.html",
        {"error_code": safe_code},
        status=safe_code,
    )
