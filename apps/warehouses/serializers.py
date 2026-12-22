"""Serializers for Warehouse CRUD and read-only StockBalance views."""

from __future__ import annotations

from rest_framework import serializers

from apps.organizations.models import Organization
from apps.warehouses.models import StockBalance, Warehouse


class WarehouseSerializer(serializers.ModelSerializer[Warehouse]):
    """Serializer for tenant-scoped Warehouse CRUD."""

    class Meta:
        model = Warehouse
        fields = ("id", "name", "code", "address", "is_active", "created_at", "updated_at")
        read_only_fields = ("id", "created_at", "updated_at")

    def validate_code(self, value: str) -> str:
        cleaned = value.strip().upper()
        if not cleaned:
            raise serializers.ValidationError("Warehouse code cannot be blank.")
        org: Organization = self.context["request"].organization
        qs = Warehouse.objects.for_org(org).filter(code=cleaned)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "A warehouse with this code already exists in your organization."
            )
        return cleaned


class StockBalanceSerializer(serializers.ModelSerializer[StockBalance]):
    """Read-only serializer for StockBalance projection."""

    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    warehouse_code = serializers.CharField(source="warehouse.code", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_unit = serializers.CharField(source="product.unit", read_only=True)
    min_stock_level = serializers.DecimalField(
        source="product.min_stock_level",
        max_digits=12,
        decimal_places=3,
        read_only=True,
    )
    category_name = serializers.CharField(
        source="product.category.name",
        read_only=True,
        default=None,
    )

    class Meta:
        model = StockBalance
        fields = (
            "id",
            "warehouse",
            "warehouse_name",
            "warehouse_code",
            "product",
            "product_sku",
            "product_name",
            "product_unit",
            "category_name",
            "quantity",
            "min_stock_level",
            "updated_at",
        )
        read_only_fields = fields
