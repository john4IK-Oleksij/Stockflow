"""Tenant-isolated Product Catalog models: Category and Product."""

from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.db.models import Q

from apps.common.models import TenantModel


class Category(TenantModel):
    """Product category scoped to a single Organization."""

    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "name"],
                name="uniq_category_org_name",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class Product(TenantModel):
    """Catalog SKU scoped to a single Organization."""

    class Unit(models.TextChoices):
        PCS = "pcs", "Pieces"
        KG = "kg", "Kilograms"
        L = "l", "Liters"
        BOX = "box", "Boxes"

    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
    )
    sku = models.CharField(max_length=64)
    name = models.CharField(max_length=200)
    unit = models.CharField(max_length=16, choices=Unit.choices, default=Unit.PCS)
    min_stock_level = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=Decimal("0.000"),
    )
    default_cost_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "sku"],
                name="uniq_product_org_sku",
            ),
            models.CheckConstraint(
                condition=Q(min_stock_level__gte=0),
                name="chk_product_min_stock_gte_0",
            ),
            models.CheckConstraint(
                condition=Q(default_cost_price__gte=0),
                name="chk_product_cost_gte_0",
            ),
        ]
        indexes = [
            models.Index(fields=["organization", "sku"]),
            models.Index(fields=["organization", "is_active", "name"]),
        ]

    def __str__(self) -> str:
        return f"{self.sku} — {self.name}"
