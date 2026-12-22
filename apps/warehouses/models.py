"""Multi-warehouse storage models: Warehouse and StockBalance."""

from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.db.models import Q

from apps.catalog.models import Product
from apps.common.models import TenantModel


class Warehouse(TenantModel):
    """Physical or logical storage location belonging to an Organization."""

    name = models.CharField(max_length=120)
    code = models.CharField(max_length=32)
    address = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "code"],
                name="uniq_warehouse_org_code",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.code} — {self.name}"


class StockBalance(TenantModel):
    """Materialized stock projection for (organization, warehouse, product).

    Never mutated directly via CRUD; updated exclusively by InventoryService.
    """

    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.CASCADE,
        related_name="balances",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="balances",
    )
    quantity = models.DecimalField(
        max_digits=14,
        decimal_places=3,
        default=Decimal("0.000"),
    )

    class Meta:
        ordering = ["warehouse__name", "product__name"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "warehouse", "product"],
                name="uniq_balance_org_wh_prod",
            ),
            models.CheckConstraint(
                condition=Q(quantity__gte=0),
                name="chk_balance_qty_gte_0",
            ),
        ]
        indexes = [
            models.Index(fields=["organization", "warehouse"]),
            models.Index(fields=["organization", "product"]),
        ]

    def __str__(self) -> str:
        return f"{self.warehouse.code}:{self.product.sku}={self.quantity}"
