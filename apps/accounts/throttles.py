"""DRF throttle classes for authentication endpoints."""

from rest_framework.throttling import AnonRateThrottle


class AuthAnonRateThrottle(AnonRateThrottle):
    """Rate limit anonymous authentication attempts (login, register, refresh)."""

    scope = "auth_anon"
