"""JWT authentication backend enforcing CustomUser.token_version."""

from __future__ import annotations

from typing import Any

from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import Token

from apps.accounts.models import CustomUser


class VersionedJWTAuthentication(JWTAuthentication):
    """Rejects JWTs whose token_version no longer matches the user's current version."""

    def get_user(self, validated_token: Token) -> Any:
        user: CustomUser = super().get_user(validated_token)
        token_version = validated_token.get("token_version")
        if token_version != user.token_version:
            raise AuthenticationFailed(
                detail="Token has been revoked.",
                code="token_revoked",
            )
        return user


class VersionedJWTAuthenticationScheme(OpenApiAuthenticationExtension):
    """OpenAPI schema extension for VersionedJWTAuthentication."""

    target_class = "apps.accounts.authentication.VersionedJWTAuthentication"
    name = "jwtAuth"

    def get_security_definition(self, auto_schema: Any) -> dict[str, Any]:
        return {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
        }
