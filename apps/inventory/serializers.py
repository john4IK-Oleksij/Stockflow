"""Serializers for immutable StockMovement ledger endpoints."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from rest_framework import serializers

from apps.catalog.models import Product
from apps.inventory.models import StockMovement
from apps.organizations.models import Organization
from apps.warehouses.models import Warehouse


class StockMovementSerializer(serializers.ModelSerializer[StockMovement]):
    """Read-only serializer for StockMovement ledger records."""

    product_sku = serializers.CharField(source="product.sku", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    source_warehouse_code = serializers.CharField(
        source="source_warehouse.code",
        read_only=True,
        default=None,
    )
    target_warehouse_code = serializers.CharField(
        source="target_warehouse.code",
        read_only=True,
        default=None,
    )
    performed_by_email = serializers.EmailField(source="performed_by.email", read_only=True)

    class Meta:
        model = StockMovement
        fields = (
            "id",
            "movement_type",
            "product",
            "product_sku",
            "product_name",
            "source_warehouse",
            "source_warehouse_code",
            "target_warehouse",
            "target_warehouse_code",
            "quantity",
            "unit_cost",
            "reference_type",
            "reference_id",
            "note",
            "performed_by",
            "performed_by_email",
            "created_at",
        )
        read_only_fields = fields


class StockMovementCreateSerializer(serializers.Serializer[dict[str, Any]]):
    """Input serializer for executing IN, OUT, TRANSFER, or ADJUSTMENT movements."""

    movement_type = serializers.ChoiceField(choices=StockMovement.MovementType.choices)
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.all())
    source_warehouse = serializers.PrimaryKeyRelatedField(
        queryset=Warehouse.objects.all(),
        required=False,
        allow_null=True,
    )
    target_warehouse = serializers.PrimaryKeyRelatedField(
        queryset=Warehouse.objects.all(),
        required=False,
        allow_null=True,
    )
    warehouse = serializers.PrimaryKeyRelatedField(
        queryset=Warehouse.objects.all(),
        required=False,
        allow_null=True,
    )
    quantity = serializers.DecimalField(
        max_digits=14,
        decimal_places=3,
        required=False,
    )
    new_quantity = serializers.DecimalField(
        max_digits=14,
        decimal_places=3,
        required=False,
    )
    unit_cost = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        allow_null=True,
    )
    note = serializers.CharField(required=False, allow_blank=True, default="")

    def _check_org(self, obj: Any, field_name: str, org: Organization) -> None:
        if obj is not None and obj.organization_id != org.id:
            raise serializers.ValidationError(
                {field_name: f"Selected {field_name} does not belong to your organization."}
            )

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        org: Organization = self.context["request"].organization
        m_type: str = attrs["movement_type"]

        self._check_org(attrs["product"], "product", org)
        self._check_org(attrs.get("source_warehouse"), "source_warehouse", org)
        self._check_org(attrs.get("target_warehouse"), "target_warehouse", org)
        self._check_org(attrs.get("warehouse"), "warehouse", org)

        if m_type == StockMovement.MovementType.IN:
            if not attrs.get("target_warehouse"):
                raise serializers.ValidationError(
                    {"target_warehouse": "target_warehouse is required for IN movements."}
                )
            if attrs.get("quantity") is None or attrs["quantity"] <= Decimal("0"):
                raise serializers.ValidationError(
                    {"quantity": "quantity must be > 0 for IN movements."}
                )
            if attrs.get("unit_cost") is None:
                attrs["unit_cost"] = attrs["product"].default_cost_price

        elif m_type == StockMovement.MovementType.OUT:
            if not attrs.get("source_warehouse"):
                raise serializers.ValidationError(
                    {"source_warehouse": "source_warehouse is required for OUT movements."}
                )
            if attrs.get("quantity") is None or attrs["quantity"] <= Decimal("0"):
                raise serializers.ValidationError(
                    {"quantity": "quantity must be > 0 for OUT movements."}
                )

        elif m_type == StockMovement.MovementType.TRANSFER:
            if not attrs.get("source_warehouse") or not attrs.get("target_warehouse"):
                raise serializers.ValidationError(
                    "Both source_warehouse and target_warehouse are required for TRANSFER."
                )
            if attrs["source_warehouse"].id == attrs["target_warehouse"].id:
                raise serializers.ValidationError(
                    "source_warehouse and target_warehouse must be different."
                )
            if attrs.get("quantity") is None or attrs["quantity"] <= Decimal("0"):
                raise serializers.ValidationError(
                    {"quantity": "quantity must be > 0 for TRANSFER movements."}
                )

        elif m_type == StockMovement.MovementType.ADJUSTMENT:
            wh = (
                attrs.get("warehouse")
                or attrs.get("target_warehouse")
                or attrs.get("source_warehouse")
            )
            if wh is None:
                raise serializers.ValidationError(
                    {"warehouse": "warehouse is required for ADJUSTMENT movements."}
                )
            attrs["warehouse"] = wh
            if attrs.get("new_quantity") is None or attrs["new_quantity"] < Decimal("0"):
                raise serializers.ValidationError(
                    {"new_quantity": "new_quantity (>= 0) is required for ADJUSTMENT movements."}
                )

        return attrs
