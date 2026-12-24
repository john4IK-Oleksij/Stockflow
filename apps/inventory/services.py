"""Authoritative InventoryService enforcing atomic ledger mutations, row locking, and FIFO COGS."""

from __future__ import annotations

import uuid
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction

from apps.accounts.models import CustomUser
from apps.audit.services import AuditService
from apps.catalog.models import Product
from apps.inventory.models import StockBatch, StockMovement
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


class InventoryInvariantError(InventoryDomainError):
    """Raised when stored balances cannot be reconciled with FIFO batch records."""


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


def _consume_fifo_batches(
    *,
    org: Organization,
    warehouse: Warehouse,
    product: Product,
    quantity: Decimal,
) -> tuple[Decimal, list[tuple[Decimal, Decimal, object]]]:
    """Consume open StockBatches in FIFO order (received_at ASC).

    Returns (total_cogs, [(consumed_qty, unit_cost, received_at), ...]).
    """
    open_batches = list(
        StockBatch.objects.select_for_update()
        .filter(
            organization=org,
            warehouse=warehouse,
            product=product,
            remaining_quantity__gt=Decimal("0"),
        )
        .order_by("received_at", "id")
    )

    remaining_to_consume = quantity
    total_cogs = Decimal("0.00")
    consumed_slices: list[tuple[Decimal, Decimal, object]] = []

    for batch in open_batches:
        if remaining_to_consume <= Decimal("0"):
            break
        take = min(batch.remaining_quantity, remaining_to_consume)
        batch.remaining_quantity = (batch.remaining_quantity - take).quantize(
            QTY_QUANT, rounding=ROUND_HALF_UP
        )
        batch.save(update_fields=["remaining_quantity", "updated_at"])
        total_cogs += take * batch.unit_cost
        consumed_slices.append((take, batch.unit_cost, batch.received_at))
        remaining_to_consume = (remaining_to_consume - take).quantize(
            QTY_QUANT, rounding=ROUND_HALF_UP
        )

    if remaining_to_consume > Decimal("0"):
        raise InventoryInvariantError(
            "Stock balance exceeds the remaining quantity recorded in FIFO batches."
        )

    return total_cogs, consumed_slices


class InventoryService:
    """Single authoritative entry point for all stock balance & FIFO batch mutations."""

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

        movement = StockMovement.objects.create(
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

        StockBatch.objects.create(
            organization=org,
            product=product,
            warehouse=target_warehouse,
            source_movement=movement,
            initial_quantity=qty,
            remaining_quantity=qty,
            unit_cost=cost,
            received_at=movement.created_at,
        )
        if product.default_cost_price != cost:
            product.default_cost_price = cost
            product.save(update_fields=["default_cost_price", "updated_at"])
        return movement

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

        total_cogs, _ = _consume_fifo_batches(
            org=org,
            warehouse=source_warehouse,
            product=product,
            quantity=qty,
        )
        weighted_unit_cost = (total_cogs / qty).quantize(COST_QUANT, rounding=ROUND_HALF_UP)

        balance.quantity = (balance.quantity - qty).quantize(QTY_QUANT, rounding=ROUND_HALF_UP)
        balance.save(update_fields=["quantity", "updated_at"])

        return StockMovement.objects.create(
            organization=org,
            movement_type=StockMovement.MovementType.OUT,
            product=product,
            source_warehouse=source_warehouse,
            quantity=qty,
            unit_cost=weighted_unit_cost,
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

        total_cogs, consumed_slices = _consume_fifo_batches(
            org=org,
            warehouse=source_warehouse,
            product=product,
            quantity=qty,
        )
        weighted_unit_cost = (total_cogs / qty).quantize(COST_QUANT, rounding=ROUND_HALF_UP)

        source_balance.quantity = (source_balance.quantity - qty).quantize(
            QTY_QUANT, rounding=ROUND_HALF_UP
        )
        target_balance.quantity = (target_balance.quantity + qty).quantize(
            QTY_QUANT, rounding=ROUND_HALF_UP
        )
        source_balance.save(update_fields=["quantity", "updated_at"])
        target_balance.save(update_fields=["quantity", "updated_at"])

        movement = StockMovement.objects.create(
            organization=org,
            movement_type=StockMovement.MovementType.TRANSFER,
            product=product,
            source_warehouse=source_warehouse,
            target_warehouse=target_warehouse,
            quantity=qty,
            unit_cost=weighted_unit_cost,
            reference_type="MANUAL",
            note=note,
            performed_by=user,
        )

        # Preserve original unit_cost and received_at in destination warehouse batches.
        for slice_qty, slice_cost, slice_received_at in consumed_slices:
            StockBatch.objects.create(
                organization=org,
                product=product,
                warehouse=target_warehouse,
                source_movement=movement,
                initial_quantity=slice_qty,
                remaining_quantity=slice_qty,
                unit_cost=slice_cost,
                received_at=slice_received_at,
            )

        return movement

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
        previous_qty = balance.quantity
        delta = (target_qty - previous_qty).quantize(QTY_QUANT, rounding=ROUND_HALF_UP)
        if delta == Decimal("0.000"):
            raise InvalidMovementError("New quantity equals current stock balance.")

        balance.quantity = target_qty
        balance.save(update_fields=["quantity", "updated_at"])

        if delta > Decimal("0"):
            movement = StockMovement.objects.create(
                organization=org,
                movement_type=StockMovement.MovementType.ADJUSTMENT,
                product=product,
                target_warehouse=warehouse,
                quantity=delta,
                unit_cost=product.default_cost_price,
                reference_type="MANUAL",
                note=note or f"Adjusted balance to {target_qty}",
                performed_by=user,
            )
            StockBatch.objects.create(
                organization=org,
                product=product,
                warehouse=warehouse,
                source_movement=movement,
                initial_quantity=delta,
                remaining_quantity=delta,
                unit_cost=product.default_cost_price,
                received_at=movement.created_at,
            )
        else:
            abs_delta = abs(delta)
            total_cogs, _ = _consume_fifo_batches(
                org=org,
                warehouse=warehouse,
                product=product,
                quantity=abs_delta,
            )
            weighted_unit_cost = (total_cogs / abs_delta).quantize(
                COST_QUANT, rounding=ROUND_HALF_UP
            )
            movement = StockMovement.objects.create(
                organization=org,
                movement_type=StockMovement.MovementType.ADJUSTMENT,
                product=product,
                source_warehouse=warehouse,
                quantity=abs_delta,
                unit_cost=weighted_unit_cost,
                reference_type="MANUAL",
                note=note or f"Adjusted balance to {target_qty}",
                performed_by=user,
            )

        AuditService.log_event(
            organization=org,
            actor=user,
            action="STOCK_ADJUSTED",
            entity_type="StockBalance",
            entity_id=balance.id,
            before_state={"quantity": str(previous_qty)},
            after_state={"quantity": str(target_qty), "movement_id": str(movement.id)},
        )
        return movement
