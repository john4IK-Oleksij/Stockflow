"""Authoritative InventoryService enforcing atomic ledger mutations and row locking."""

from __future__ import annotations

import uuid
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction

from apps.accounts.models import CustomUser
from apps.catalog.models import Product
from apps.inventory.models import StockMovement
from apps.organizations.models import Organization
from apps.warehouses.models import StockBalance, Warehouse

QTY_QUANT = Decimal("0.001")
COST_QUANT = Decimal("0.01")


class InventoryDomainError(Exception):
    """Base domain error for inventory operations."""


class InsufficientStockError(InventoryDomainError):
    """Raised when an OUT or TRANSFER exceeds available warehouse balance (HTTP 409)."""


class InvalidMovementError(InventoryDomainError):
    """Raised when a movement violates business or cross-tenant invariants (HTTP 400)."""


def _validate_positive_qty(quantity: Decimal) -> Decimal:
    if not isinstance(quantity, Decimal) or not quantity.is_finite() or quantity <= Decimal("0"):
        raise InvalidMovementError("Quantity must be a finite number greater than 0.")
    return quantity.quantize(QTY_QUANT, rounding=ROUND_HALF_UP)


def _validate_non_negative_decimal(value: Decimal, field_name: str, quant: Decimal) -> Decimal:
    if not isinstance(value, Decimal) or not value.is_finite() or value < Decimal("0"):
        raise InvalidMovementError(f"{field_name} must be a finite number >= 0.")
    return value.quantize(quant, rounding=ROUND_HALF_UP)


def _ensure_same_org(
    *,
    org: Organization,
    product: Product,
    warehouses: list[Warehouse],
) -> None:
    if product.organization_id != org.id:
        raise InvalidMovementError("Product does not belong to this organization.")
    for wh in warehouses:
        if wh.organization_id != org.id:
            raise InvalidMovementError("Warehouse does not belong to this organization.")


def _get_or_create_locked_balance(
    *,
    org: Organization,
    warehouse: Warehouse,
    product: Product,
) -> StockBalance:
    balance = (
        StockBalance.objects.select_for_update()
        .filter(organization=org, warehouse=warehouse, product=product)
        .first()
    )
    if balance is None:
        balance, _ = StockBalance.objects.get_or_create(
            organization=org,
            warehouse=warehouse,
            product=product,
            defaults={"quantity": Decimal("0.000")},
        )
        balance = StockBalance.objects.select_for_update().get(pk=balance.pk)
    return balance


class InventoryService:
    """Single authoritative entry point for all stock balance mutations."""

    @staticmethod
    @transaction.atomic
    def receive_stock(
        *,
        org: Organization,
        product: Product,
        target_warehouse: Warehouse,
        quantity: Decimal,
        unit_cost: Decimal,
        user: CustomUser,
        reference_type: str = "MANUAL",
        reference_id: uuid.UUID | None = None,
        note: str = "",
    ) -> StockMovement:
        qty = _validate_positive_qty(quantity)
        cost = _validate_non_negative_decimal(unit_cost, "unit_cost", COST_QUANT)
        _ensure_same_org(org=org, product=product, warehouses=[target_warehouse])

        balance = _get_or_create_locked_balance(
            org=org,
            warehouse=target_warehouse,
            product=product,
        )
        balance.quantity = (balance.quantity + qty).quantize(QTY_QUANT, rounding=ROUND_HALF_UP)
        balance.save(update_fields=["quantity", "updated_at"])

        return StockMovement.objects.create(
            organization=org,
            movement_type=StockMovement.MovementType.IN,
            product=product,
            target_warehouse=target_warehouse,
            quantity=qty,
            unit_cost=cost,
            reference_type=reference_type,
            reference_id=reference_id,
            note=note,
            performed_by=user,
        )

    @staticmethod
    @transaction.atomic
    def write_off_stock(
        *,
        org: Organization,
        product: Product,
        source_warehouse: Warehouse,
        quantity: Decimal,
        user: CustomUser,
        reference_type: str = "MANUAL",
        reference_id: uuid.UUID | None = None,
        note: str = "",
    ) -> StockMovement:
        qty = _validate_positive_qty(quantity)
        _ensure_same_org(org=org, product=product, warehouses=[source_warehouse])

        balance = (
            StockBalance.objects.select_for_update()
            .filter(organization=org, warehouse=source_warehouse, product=product)
            .first()
        )
        if balance is None or balance.quantity < qty:
            available = balance.quantity if balance is not None else Decimal("0.000")
            raise InsufficientStockError(
                f"Insufficient stock for {product.sku} in {source_warehouse.code}: "
                f"available={available}, requested={qty}."
            )

        balance.quantity = (balance.quantity - qty).quantize(QTY_QUANT, rounding=ROUND_HALF_UP)
        balance.save(update_fields=["quantity", "updated_at"])

        return StockMovement.objects.create(
            organization=org,
            movement_type=StockMovement.MovementType.OUT,
            product=product,
            source_warehouse=source_warehouse,
            quantity=qty,
            reference_type=reference_type,
            reference_id=reference_id,
            note=note,
            performed_by=user,
        )

    @staticmethod
    @transaction.atomic
    def transfer_stock(
        *,
        org: Organization,
        product: Product,
        source_warehouse: Warehouse,
        target_warehouse: Warehouse,
        quantity: Decimal,
        user: CustomUser,
        note: str = "",
    ) -> StockMovement:
        qty = _validate_positive_qty(quantity)
        _ensure_same_org(
            org=org,
            product=product,
            warehouses=[source_warehouse, target_warehouse],
        )
        if source_warehouse.id == target_warehouse.id:
            raise InvalidMovementError("Source and target warehouses must be different.")

        # Deadlock prevention: always lock warehouses in deterministic UUID ascending order.
        ordered_warehouses = sorted([source_warehouse, target_warehouse], key=lambda w: w.id)
        locked_balances: dict[uuid.UUID, StockBalance] = {}
        for wh in ordered_warehouses:
            locked_balances[wh.id] = _get_or_create_locked_balance(
                org=org,
                warehouse=wh,
                product=product,
            )

        source_balance = locked_balances[source_warehouse.id]
        target_balance = locked_balances[target_warehouse.id]

        if source_balance.quantity < qty:
            raise InsufficientStockError(
                f"Insufficient stock for {product.sku} in {source_warehouse.code}: "
                f"available={source_balance.quantity}, requested={qty}."
            )

        source_balance.quantity = (source_balance.quantity - qty).quantize(
            QTY_QUANT, rounding=ROUND_HALF_UP
        )
        target_balance.quantity = (target_balance.quantity + qty).quantize(
            QTY_QUANT, rounding=ROUND_HALF_UP
        )
        source_balance.save(update_fields=["quantity", "updated_at"])
        target_balance.save(update_fields=["quantity", "updated_at"])

        return StockMovement.objects.create(
            organization=org,
            movement_type=StockMovement.MovementType.TRANSFER,
            product=product,
            source_warehouse=source_warehouse,
            target_warehouse=target_warehouse,
            quantity=qty,
            reference_type="MANUAL",
            note=note,
            performed_by=user,
        )

    @staticmethod
    @transaction.atomic
    def adjust_stock(
        *,
        org: Organization,
        product: Product,
        warehouse: Warehouse,
        new_quantity: Decimal,
        user: CustomUser,
        note: str = "",
    ) -> StockMovement:
        target_qty = _validate_non_negative_decimal(new_quantity, "new_quantity", QTY_QUANT)
        _ensure_same_org(org=org, product=product, warehouses=[warehouse])

        balance = _get_or_create_locked_balance(
            org=org,
            warehouse=warehouse,
            product=product,
        )
        delta = (target_qty - balance.quantity).quantize(QTY_QUANT, rounding=ROUND_HALF_UP)
        if delta == Decimal("0.000"):
            raise InvalidMovementError("New quantity equals current stock balance.")

        balance.quantity = target_qty
        balance.save(update_fields=["quantity", "updated_at"])

        if delta > Decimal("0"):
            return StockMovement.objects.create(
                organization=org,
                movement_type=StockMovement.MovementType.ADJUSTMENT,
                product=product,
                target_warehouse=warehouse,
                quantity=delta,
                reference_type="MANUAL",
                note=note or f"Adjusted balance to {target_qty}",
                performed_by=user,
            )

        return StockMovement.objects.create(
            organization=org,
            movement_type=StockMovement.MovementType.ADJUSTMENT,
            product=product,
            source_warehouse=warehouse,
            quantity=abs(delta),
            reference_type="MANUAL",
            note=note or f"Adjusted balance to {target_qty}",
            performed_by=user,
        )
