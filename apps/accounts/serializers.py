"""Serializers for CustomUser authentication and profile endpoints."""

from __future__ import annotations

from typing import Any

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import (
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)
from rest_framework_simplejwt.tokens import RefreshToken, Token

from apps.accounts.models import CustomUser
from apps.accounts.services import register_user


class VersionedTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Embeds CustomUser.token_version into issued access and refresh JWTs."""

    @classmethod
    def get_token(cls, user: Any) -> Token:
        token = super().get_token(user)
        token["token_version"] = user.token_version
        return token


class VersionedTokenRefreshSerializer(TokenRefreshSerializer):
    """Ensures refresh tokens match user's current token_version and active status."""

    def validate(self, attrs: dict[str, Any]) -> dict[str, str]:
        refresh = RefreshToken(attrs["refresh"])
        user_id = refresh.get("user_id")
        token_version = refresh.get("token_version")

        try:
            user = CustomUser.objects.get(pk=user_id, is_active=True)
        except CustomUser.DoesNotExist as exc:
            raise AuthenticationFailed(
                detail="User account is inactive or does not exist.",
                code="user_inactive",
            ) from exc

        if token_version != user.token_version:
            raise AuthenticationFailed(
                detail="Refresh token has been revoked.",
                code="token_revoked",
            )

        data = super().validate(attrs)
        return data


class RegisterSerializer(serializers.ModelSerializer[CustomUser]):
    """Serializer for user registration (strict field allowlist)."""

    password = serializers.CharField(write_only=True, min_length=8, max_length=128)

    class Meta:
        model = CustomUser
        fields = ("id", "email", "password", "full_name")
        read_only_fields = ("id",)

    def validate_email(self, value: str) -> str:
        normalized = value.strip().lower()
        if CustomUser.objects.filter(email__iexact=normalized).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return normalized

    def validate_password(self, value: str) -> str:
        validate_password(value)
        return value

    def create(self, validated_data: dict[str, Any]) -> CustomUser:
        return register_user(
            email=validated_data["email"],
            password=validated_data["password"],
            full_name=validated_data.get("full_name", ""),
        )


class LogoutSerializer(serializers.Serializer[dict[str, Any]]):
    """Serializer for refresh token blacklisting."""

    refresh = serializers.CharField(required=True)


class ChangePasswordSerializer(serializers.Serializer[dict[str, Any]]):
    """Serializer for changing the authenticated user's password."""

    current_password = serializers.CharField(write_only=True, required=True)
    new_password = serializers.CharField(
        write_only=True,
        required=True,
        min_length=8,
        max_length=128,
    )

    def validate_current_password(self, value: str) -> str:
        user: CustomUser = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def validate_new_password(self, value: str) -> str:
        user: CustomUser = self.context["request"].user
        validate_password(value, user=user)
        return value


class UserMembershipSummarySerializer(serializers.Serializer[Any]):
    """Compact membership summary returned inside /api/v1/auth/me/."""

    id = serializers.UUIDField(read_only=True)
    organization_id = serializers.UUIDField(source="organization.id", read_only=True)
    organization_name = serializers.CharField(source="organization.name", read_only=True)
    organization_slug = serializers.CharField(source="organization.slug", read_only=True)
    role = serializers.CharField(read_only=True)


class MeSerializer(serializers.ModelSerializer[CustomUser]):
    """Current authenticated user profile with active organization memberships."""

    memberships = serializers.SerializerMethodField()

    class Meta:
        model = CustomUser
        fields = ("id", "email", "full_name", "memberships")
        read_only_fields = fields

    def get_memberships(self, obj: CustomUser) -> list[dict[str, Any]]:
        active_memberships = [
            m for m in obj.memberships.all() if m.is_active and m.organization.is_active
        ]
        return UserMembershipSummarySerializer(active_memberships, many=True).data
