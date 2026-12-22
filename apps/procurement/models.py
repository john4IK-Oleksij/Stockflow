"""Procurement models: Supplier, PurchaseOrder, and PurchaseOrderItem."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.catalog.models import Product
from apps.common.models import BaseModel, TenantModel
from apps.warehouses.models import Warehouse


class Supplier(TenantModel):
    """External vendor scoped to a single Organization."""

    name = models.CharField(max_length=150)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=32, blank=True)
    address = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "name"],
                name="uniq_supplier_org_name",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class PurchaseOrder(TenantModel):
    """Purchase order with strict state machine lifecycle."""

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        APPROVED = "APPROVED", "Approved"
        ORDERED = "ORDERED", "Ordered"
        RECEIVED = "RECEIVED", "Received"
        CANCELLED = "CANCELLED", "Cancelled"

    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name="purchase_orders",
    )
    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="purchase_orders",
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    order_number = models.CharField(max_length=32)
    expected_date = models.DateField(null=True, blank=True)
    received_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_pos",
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "order_number"],
                name="uniq_po_org_number",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.order_number} [{self.status}]"


class PurchaseOrderItem(BaseModel):
    """Line item belonging to a PurchaseOrder."""

    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="po_items",
    )
    quantity = models.DecimalField(max_digits=14, decimal_places=3)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["purchase_order", "product"],
                name="uniq_po_item_product",
            ),
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name="chk_po_item_qty_gt_0",
            ),
            models.CheckConstraint(
                condition=Q(unit_cost__gte=0),
                name="chk_po_item_cost_gte_0",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.purchase_order.order_number}: {self.product.sku} x{self.quantity}"
