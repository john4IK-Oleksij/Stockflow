"""Serializers for Organization and Membership endpoints."""

from __future__ import annotations

from typing import Any

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from apps.organizations.models import Membership, Organization


class OrganizationSerializer(serializers.ModelSerializer[Organization]):
    """Serializer for listing and creating organizations."""

    class Meta:
        model = Organization
        fields = ("id", "name", "slug", "currency", "is_active", "created_at", "updated_at")
        read_only_fields = ("id", "is_active", "created_at", "updated_at")

    def validate_currency(self, value: str) -> str:
        cleaned = value.strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise serializers.ValidationError("Currency must be a 3-letter ISO code (e.g., UAH).")
        return cleaned


class OrganizationUpdateSerializer(serializers.ModelSerializer[Organization]):
    """Serializer for updating current organization settings (slug & is_active locked)."""

    class Meta:
        model = Organization
        fields = ("id", "name", "slug", "currency", "is_active", "created_at", "updated_at")
        read_only_fields = ("id", "slug", "is_active", "created_at", "updated_at")

    def validate_currency(self, value: str) -> str:
        cleaned = value.strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise serializers.ValidationError("Currency must be a 3-letter ISO code (e.g., UAH).")
        return cleaned


class MembershipSerializer(serializers.ModelSerializer[Membership]):
    """Read-only serializer for organization members."""

    user_id = serializers.UUIDField(source="user.id", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    full_name = serializers.CharField(source="user.full_name", read_only=True)

    class Meta:
        model = Membership
        fields = ("id", "user_id", "email", "full_name", "role", "is_active", "created_at")
        read_only_fields = fields


class MembershipCreateSerializer(serializers.Serializer[dict[str, Any]]):
    """Input serializer for inviting an existing user or provisioning a new employee."""

    email = serializers.EmailField(required=True)
    role = serializers.ChoiceField(choices=Membership.Role.choices, required=True)
    full_name = serializers.CharField(required=False, allow_blank=True, max_length=150, default="")
    password = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=True,
        min_length=8,
        max_length=128,
        default="",
    )

    def validate_password(self, value: str) -> str:
        if value:
            validate_password(value)
        return value


class MembershipUpdateSerializer(serializers.Serializer[dict[str, Any]]):
    """Input serializer for updating a member's role or active status."""

    role = serializers.ChoiceField(choices=Membership.Role.choices, required=False)
    is_active = serializers.BooleanField(required=False)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        if "role" not in attrs and "is_active" not in attrs:
            raise serializers.ValidationError("Provide at least one of 'role' or 'is_active'.")
        return attrs


class InviteCreateSerializer(serializers.Serializer[dict[str, Any]]):
    """Input serializer for sending a 15-minute email invite to a new employee."""

    email = serializers.EmailField(required=True)
    full_name = serializers.CharField(required=False, allow_blank=True, max_length=150, default="")
    role = serializers.ChoiceField(choices=Membership.Role.choices, required=True)


class InviteAcceptSerializer(serializers.Serializer[dict[str, Any]]):
    """Input serializer for accepting a 15-minute invite and setting a password."""

    token = serializers.CharField(required=True, max_length=96)
    password = serializers.CharField(write_only=True, required=True, min_length=8, max_length=128)
    full_name = serializers.CharField(required=False, allow_blank=True, max_length=150, default="")

    def validate_password(self, value: str) -> str:
        validate_password(value)
        return value
