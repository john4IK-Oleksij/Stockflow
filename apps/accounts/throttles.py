"""DRF throttle classes for authentication endpoints."""

from typing import Any

from rest_framework.permissions import SAFE_METHODS
from rest_framework.request import Request
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class AuthAnonRateThrottle(AnonRateThrottle):
    """Rate limit anonymous authentication attempts (login, register, refresh)."""

    scope = "auth_anon"


class WriteUserRateThrottle(UserRateThrottle):
    """Shared-cache limit for authenticated write-heavy API endpoints."""

    scope = "write"

    def allow_request(self, request: Request, view: Any) -> bool:
        if request.method in SAFE_METHODS:
            return True
        return super().allow_request(request, view)


class ExportUserRateThrottle(WriteUserRateThrottle):
    """Tighter limit for report generation, which consumes worker and database capacity."""

    scope = "export"
