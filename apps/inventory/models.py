"""Immutable StockMovement ledger model with DB-level direction and positivity checks."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import F, Q

from apps.catalog.models import Product
from apps.common.models import TenantModel
from apps.warehouses.models import Warehouse


class StockMovement(TenantModel):
    """Immutable inventory ledger entry recording every stock mutation."""

    class MovementType(models.TextChoices):
        IN = "IN", "Receipt"
        OUT = "OUT", "Write-off / Sale"
        TRANSFER = "TRANSFER", "Transfer"
        ADJUSTMENT = "ADJUSTMENT", "Adjustment"

    movement_type = models.CharField(max_length=16, choices=MovementType.choices)
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="movements",
    )
    source_warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="outgoing_movements",
    )
    target_warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="incoming_movements",
    )
    quantity = models.DecimalField(max_digits=14, decimal_places=3)
    unit_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )
    reference_type = models.CharField(max_length=32, blank=True)
    reference_id = models.UUIDField(null=True, blank=True)
    note = models.TextField(blank=True)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="stock_movements",
    )

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name="chk_movement_qty_gt_0",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        movement_type="IN",
                        target_warehouse__isnull=False,
                        source_warehouse__isnull=True,
                    )
                    | Q(
                        movement_type="OUT",
                        source_warehouse__isnull=False,
                        target_warehouse__isnull=True,
                    )
                    | (
                        Q(
                            movement_type="TRANSFER",
                            source_warehouse__isnull=False,
                            target_warehouse__isnull=False,
                        )
                        & ~Q(source_warehouse=F("target_warehouse"))
                    )
                    | Q(
                        movement_type="ADJUSTMENT",
                        target_warehouse__isnull=False,
                        source_warehouse__isnull=True,
                    )
                    | Q(
                        movement_type="ADJUSTMENT",
                        source_warehouse__isnull=False,
                        target_warehouse__isnull=True,
                    )
                ),
                name="chk_movement_warehouse_direction",
            ),
        ]
        indexes = [
            models.Index(fields=["organization", "-created_at"]),
            models.Index(fields=["organization", "product", "-created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.movement_type} {self.product.sku} x{self.quantity}"


class StockBatch(TenantModel):
    """FIFO cost-accounting batch created on stock receipt or transfer."""

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="batches",
    )
    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="batches",
    )
    source_movement = models.ForeignKey(
        StockMovement,
        on_delete=models.PROTECT,
        related_name="created_batches",
    )
    initial_quantity = models.DecimalField(max_digits=14, decimal_places=3)
    remaining_quantity = models.DecimalField(max_digits=14, decimal_places=3)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)
    received_at = models.DateTimeField(db_index=True)

    class Meta:
        ordering = ["received_at", "id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(remaining_quantity__gte=0),
                name="chk_batch_rem_gte_0",
            ),
            models.CheckConstraint(
                condition=Q(remaining_quantity__lte=F("initial_quantity")),
                name="chk_batch_rem_lte_init",
            ),
        ]
        indexes = [
            models.Index(fields=["organization", "warehouse", "product", "received_at"]),
        ]

    def __str__(self) -> str:
        return f"Batch {self.product.sku}@{self.warehouse.code} rem={self.remaining_quantity}"
