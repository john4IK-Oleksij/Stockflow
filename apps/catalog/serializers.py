"""Serializers for Category and Product with cross-tenant FK and numeric validation."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from rest_framework import serializers

from apps.catalog.models import Category, Product
from apps.organizations.models import Organization


class CategorySerializer(serializers.ModelSerializer[Category]):
    """Serializer for tenant-scoped Category CRUD."""

    class Meta:
        model = Category
        fields = ("id", "name", "description", "created_at", "updated_at")
        read_only_fields = ("id", "created_at", "updated_at")

    def validate_name(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Category name cannot be blank.")
        org: Organization = self.context["request"].organization
        qs = Category.objects.for_org(org).filter(name=cleaned)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "A category with this name already exists in your organization."
            )
        return cleaned


class ProductSerializer(serializers.ModelSerializer[Product]):
    """Serializer for tenant-scoped Product CRUD with cross-tenant category guard."""

    category_name = serializers.CharField(
        source="category.name",
        read_only=True,
        default=None,
    )
    total_stock = serializers.DecimalField(
        max_digits=14,
        decimal_places=3,
        read_only=True,
        default=Decimal("0.000"),
    )

    class Meta:
        model = Product
        fields = (
            "id",
            "category",
            "category_name",
            "sku",
            "name",
            "unit",
            "min_stock_level",
            "default_cost_price",
            "is_active",
            "total_stock",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "category_name", "total_stock", "created_at", "updated_at")

    def validate_category(self, value: Category | None) -> Category | None:
        if value is None:
            return None
        org: Organization = self.context["request"].organization
        if value.organization_id != org.id:
            raise serializers.ValidationError(
                "Selected category does not belong to your organization."
            )
        return value

    def validate_sku(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("SKU cannot be blank.")
        org: Organization = self.context["request"].organization
        qs = Product.objects.for_org(org).filter(sku=cleaned)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "A product with this SKU already exists in your organization."
            )
        return cleaned

    def validate_min_stock_level(self, value: Decimal) -> Decimal:
        if not value.is_finite() or value < Decimal("0"):
            raise serializers.ValidationError("min_stock_level must be a finite value >= 0.")
        return value

    def validate_default_cost_price(self, value: Decimal) -> Decimal:
        if not value.is_finite() or value < Decimal("0"):
            raise serializers.ValidationError("default_cost_price must be a finite value >= 0.")
        return value

    def create(self, validated_data: dict[str, Any]) -> Product:
        org: Organization = self.context["request"].organization
        return Product.objects.create(organization=org, **validated_data)
