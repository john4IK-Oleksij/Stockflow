"""Authoritative Purchase Order state machine and atomic receiving service."""

from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import CustomUser
from apps.inventory.services import InventoryService
from apps.procurement.models import PurchaseOrder


class ProcurementDomainError(Exception):
    """Base domain error for procurement operations."""


class InvalidStateTransitionError(ProcurementDomainError):
    """Raised when a PurchaseOrder transition violates the state machine (HTTP 409)."""


class ProcurementService:
    """Single authoritative state machine for PurchaseOrder lifecycle transitions."""

    @staticmethod
    @transaction.atomic
    def approve_order(*, po: PurchaseOrder) -> PurchaseOrder:
        locked_po = PurchaseOrder.objects.select_for_update().get(pk=po.pk)
        if locked_po.status != PurchaseOrder.Status.DRAFT:
            raise InvalidStateTransitionError(
                f"Cannot approve order in status '{locked_po.status}'. Must be DRAFT."
            )
        if not locked_po.items.exists():
            raise InvalidStateTransitionError(
                "Cannot approve a PurchaseOrder without at least one line item."
            )
        locked_po.status = PurchaseOrder.Status.APPROVED
        locked_po.save(update_fields=["status", "updated_at"])
        return locked_po

    @staticmethod
    @transaction.atomic
    def mark_ordered(*, po: PurchaseOrder) -> PurchaseOrder:
        locked_po = PurchaseOrder.objects.select_for_update().get(pk=po.pk)
        if locked_po.status != PurchaseOrder.Status.APPROVED:
            raise InvalidStateTransitionError(
                f"Cannot mark order as ORDERED from status '{locked_po.status}'. Must be APPROVED."
            )
        locked_po.status = PurchaseOrder.Status.ORDERED
        locked_po.save(update_fields=["status", "updated_at"])
        return locked_po

    @staticmethod
    @transaction.atomic
    def receive_order(*, po: PurchaseOrder, user: CustomUser) -> PurchaseOrder:
        locked_po = (
            PurchaseOrder.objects.select_for_update()
            .select_related("organization", "warehouse")
            .get(pk=po.pk)
        )
        if locked_po.status != PurchaseOrder.Status.ORDERED:
            raise InvalidStateTransitionError(
                f"Cannot receive order in status '{locked_po.status}'. Must be ORDERED."
            )

        items = list(locked_po.items.select_related("product").all())
        if not items:
            raise InvalidStateTransitionError("Cannot receive an empty PurchaseOrder.")

        for item in items:
            InventoryService.receive_stock(
                org=locked_po.organization,
                product=item.product,
                target_warehouse=locked_po.warehouse,
                quantity=item.quantity,
                unit_cost=item.unit_cost,
                user=user,
                reference_type="PURCHASE_ORDER",
                reference_id=locked_po.id,
                note=f"Received via {locked_po.order_number}",
            )

        locked_po.status = PurchaseOrder.Status.RECEIVED
        locked_po.received_at = timezone.now()
        locked_po.save(update_fields=["status", "received_at", "updated_at"])
        return locked_po

    @staticmethod
    @transaction.atomic
    def cancel_order(*, po: PurchaseOrder) -> PurchaseOrder:
        locked_po = PurchaseOrder.objects.select_for_update().get(pk=po.pk)
        if locked_po.status not in (
            PurchaseOrder.Status.DRAFT,
            PurchaseOrder.Status.APPROVED,
            PurchaseOrder.Status.ORDERED,
        ):
            raise InvalidStateTransitionError(
                f"Cannot cancel order in terminal status '{locked_po.status}'."
            )
        locked_po.status = PurchaseOrder.Status.CANCELLED
        locked_po.save(update_fields=["status", "updated_at"])
        return locked_po
