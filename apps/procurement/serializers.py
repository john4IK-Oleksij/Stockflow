"""Serializers for Supplier, PurchaseOrder, and nested PurchaseOrderItem."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.db import transaction
from rest_framework import serializers

from apps.accounts.models import CustomUser
from apps.catalog.models import Product
from apps.organizations.models import Organization
from apps.procurement.models import PurchaseOrder, PurchaseOrderItem, Supplier
from apps.warehouses.models import Warehouse


class SupplierSerializer(serializers.ModelSerializer[Supplier]):
    """Serializer for tenant-scoped Supplier CRUD."""

    class Meta:
        model = Supplier
        fields = (
            "id",
            "name",
            "email",
            "phone",
            "address",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def validate_name(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Supplier name cannot be blank.")
        org: Organization = self.context["request"].organization
        qs = Supplier.objects.for_org(org).filter(name=cleaned)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "A supplier with this name already exists in your organization."
            )
        return cleaned


class PurchaseOrderItemSerializer(serializers.ModelSerializer[PurchaseOrderItem]):
    """Serializer for PurchaseOrder line items."""

    product_sku = serializers.CharField(source="product.sku", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)

    class Meta:
        model = PurchaseOrderItem
        fields = ("id", "product", "product_sku", "product_name", "quantity", "unit_cost")
        read_only_fields = ("id", "product_sku", "product_name")

    def validate_quantity(self, value: Decimal) -> Decimal:
        if not value.is_finite() or value <= Decimal("0"):
            raise serializers.ValidationError("quantity must be a finite number > 0.")
        return value

    def validate_unit_cost(self, value: Decimal) -> Decimal:
        if not value.is_finite() or value < Decimal("0"):
            raise serializers.ValidationError("unit_cost must be a finite number >= 0.")
        return value


class PurchaseOrderSerializer(serializers.ModelSerializer[PurchaseOrder]):
    """Serializer for PurchaseOrder with nested items and cross-tenant FK guards."""

    items = PurchaseOrderItemSerializer(many=True, required=False)
    supplier_name = serializers.CharField(source="supplier.name", read_only=True)
    warehouse_code = serializers.CharField(source="warehouse.code", read_only=True)
    created_by_email = serializers.EmailField(source="created_by.email", read_only=True)

    class Meta:
        model = PurchaseOrder
        fields = (
            "id",
            "order_number",
            "supplier",
            "supplier_name",
            "warehouse",
            "warehouse_code",
            "status",
            "expected_date",
            "received_at",
            "created_by",
            "created_by_email",
            "notes",
            "items",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "status",
            "received_at",
            "created_by",
            "created_by_email",
            "supplier_name",
            "warehouse_code",
            "created_at",
            "updated_at",
        )

    def validate_supplier(self, value: Supplier) -> Supplier:
        org: Organization = self.context["request"].organization
        if value.organization_id != org.id:
            raise serializers.ValidationError(
                "Selected supplier does not belong to your organization."
            )
        return value

    def validate_warehouse(self, value: Warehouse) -> Warehouse:
        org: Organization = self.context["request"].organization
        if value.organization_id != org.id:
            raise serializers.ValidationError(
                "Selected warehouse does not belong to your organization."
            )
        return value

    def validate_order_number(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("order_number cannot be blank.")
        org: Organization = self.context["request"].organization
        qs = PurchaseOrder.objects.for_org(org).filter(order_number=cleaned)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                "A purchase order with this order_number already exists in your organization."
            )
        return cleaned

    def validate_items(self, value: list[dict[str, Any]]) -> list[dict[str, Any]]:
        org: Organization = self.context["request"].organization
        seen_products: set[Any] = set()
        for item in value:
            product: Product = item["product"]
            if product.organization_id != org.id:
                raise serializers.ValidationError(
                    "One or more products do not belong to your organization."
                )
            if product.id in seen_products:
                raise serializers.ValidationError(
                    f"Duplicate product '{product.sku}' in purchase order items."
                )
            seen_products.add(product.id)
        return value

    @transaction.atomic
    def create(self, validated_data: dict[str, Any]) -> PurchaseOrder:
        items_data = validated_data.pop("items", [])
        request = self.context["request"]
        org: Organization = request.organization
        user: CustomUser = request.user

        po = PurchaseOrder.objects.create(
            organization=org,
            created_by=user,
            status=PurchaseOrder.Status.DRAFT,
            **validated_data,
        )
        if items_data:
            PurchaseOrderItem.objects.bulk_create(
                [PurchaseOrderItem(purchase_order=po, **item) for item in items_data]
            )
        return po

    @transaction.atomic
    def update(self, instance: PurchaseOrder, validated_data: dict[str, Any]) -> PurchaseOrder:
        items_data = validated_data.pop("items", None)
        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        instance.save()

        if items_data is not None:
            instance.items.all().delete()
            PurchaseOrderItem.objects.bulk_create(
                [PurchaseOrderItem(purchase_order=instance, **item) for item in items_data]
            )
        return instance
