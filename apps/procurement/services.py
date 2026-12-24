"""Authoritative Purchase Order state machine and atomic receiving service."""

from __future__ import annotations

from typing import Any

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import CustomUser
from apps.audit.services import AuditService
from apps.inventory.services import InventoryService
from apps.organizations.models import Organization
from apps.procurement.models import PurchaseOrder, PurchaseOrderItem


class ProcurementDomainError(Exception):
    """Base domain error for procurement operations."""


class InvalidStateTransitionError(ProcurementDomainError):
    """Raised when a PurchaseOrder transition violates the state machine (HTTP 409)."""


class ProcurementService:
    """Single authoritative state machine for PurchaseOrder lifecycle transitions."""

    @staticmethod
    @transaction.atomic
    def create_draft_order(
        *,
        organization: Organization,
        actor: CustomUser,
        order_data: dict[str, Any],
        items_data: list[dict[str, Any]],
    ) -> PurchaseOrder:
        """Create a DRAFT purchase order and its line items atomically."""
        po = PurchaseOrder.objects.create(
            organization=organization,
            created_by=actor,
            status=PurchaseOrder.Status.DRAFT,
            **order_data,
        )
        if items_data:
            PurchaseOrderItem.objects.bulk_create(
                [PurchaseOrderItem(purchase_order=po, **item) for item in items_data]
            )
        return po

    @staticmethod
    @transaction.atomic
    def update_draft_order(
        *,
        po: PurchaseOrder,
        order_data: dict[str, Any],
        items_data: list[dict[str, Any]] | None,
        actor: CustomUser,
    ) -> PurchaseOrder:
        """Update a DRAFT order under a row lock so approval cannot race an edit."""
        locked_po = PurchaseOrder.objects.select_for_update().get(pk=po.pk)
        if locked_po.status != PurchaseOrder.Status.DRAFT:
            raise InvalidStateTransitionError(
                f"Cannot edit PurchaseOrder in status '{locked_po.status}'. Must be DRAFT."
            )

        before_state = {
            "order_number": locked_po.order_number,
            "supplier_id": str(locked_po.supplier_id),
            "warehouse_id": str(locked_po.warehouse_id),
            "item_count": locked_po.items.count(),
        }
        for attr, value in order_data.items():
            setattr(locked_po, attr, value)
        if order_data:
            locked_po.save(update_fields=[*order_data.keys(), "updated_at"])

        if items_data is not None:
            locked_po.items.all().delete()
            PurchaseOrderItem.objects.bulk_create(
                [PurchaseOrderItem(purchase_order=locked_po, **item) for item in items_data]
            )

        AuditService.log_event(
            organization=locked_po.organization,
            actor=actor,
            action="PO_UPDATED",
            entity_type="PurchaseOrder",
            entity_id=locked_po.id,
            before_state=before_state,
            after_state={
                "order_number": locked_po.order_number,
                "supplier_id": str(locked_po.supplier_id),
                "warehouse_id": str(locked_po.warehouse_id),
                "item_count": locked_po.items.count(),
            },
        )
        return locked_po

    @staticmethod
    @transaction.atomic
    def approve_order(*, po: PurchaseOrder, actor: CustomUser | None = None) -> PurchaseOrder:
        locked_po = (
            PurchaseOrder.objects.select_for_update().select_related("organization").get(pk=po.pk)
        )
        if locked_po.status != PurchaseOrder.Status.DRAFT:
            raise InvalidStateTransitionError(
                f"Cannot approve order in status '{locked_po.status}'. Must be DRAFT."
            )
        if not locked_po.items.exists():
            raise InvalidStateTransitionError(
                "Cannot approve a PurchaseOrder without at least one line item."
            )
        before_status = locked_po.status
        locked_po.status = PurchaseOrder.Status.APPROVED
        locked_po.save(update_fields=["status", "updated_at"])
        AuditService.log_event(
            organization=locked_po.organization,
            actor=actor,
            action="PO_APPROVED",
            entity_type="PurchaseOrder",
            entity_id=locked_po.id,
            before_state={"status": before_status},
            after_state={"status": locked_po.status},
        )
        return locked_po

    @staticmethod
    @transaction.atomic
    def mark_ordered(*, po: PurchaseOrder, actor: CustomUser | None = None) -> PurchaseOrder:
        locked_po = (
            PurchaseOrder.objects.select_for_update().select_related("organization").get(pk=po.pk)
        )
        if locked_po.status != PurchaseOrder.Status.APPROVED:
            raise InvalidStateTransitionError(
                f"Cannot mark order as ORDERED from status '{locked_po.status}'. Must be APPROVED."
            )
        before_status = locked_po.status
        locked_po.status = PurchaseOrder.Status.ORDERED
        locked_po.save(update_fields=["status", "updated_at"])
        AuditService.log_event(
            organization=locked_po.organization,
            actor=actor,
            action="PO_ORDERED",
            entity_type="PurchaseOrder",
            entity_id=locked_po.id,
            before_state={"status": before_status},
            after_state={"status": locked_po.status},
        )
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

        before_status = locked_po.status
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
            if item.product.default_cost_price != item.unit_cost:
                item.product.default_cost_price = item.unit_cost
                item.product.save(update_fields=["default_cost_price", "updated_at"])

        locked_po.status = PurchaseOrder.Status.RECEIVED
        locked_po.received_at = timezone.now()
        locked_po.save(update_fields=["status", "received_at", "updated_at"])
        AuditService.log_event(
            organization=locked_po.organization,
            actor=user,
            action="PO_RECEIVED",
            entity_type="PurchaseOrder",
            entity_id=locked_po.id,
            before_state={"status": before_status},
            after_state={"status": locked_po.status, "received_at": str(locked_po.received_at)},
        )
        return locked_po

    @staticmethod
    @transaction.atomic
    def cancel_order(*, po: PurchaseOrder, actor: CustomUser | None = None) -> PurchaseOrder:
        locked_po = (
            PurchaseOrder.objects.select_for_update().select_related("organization").get(pk=po.pk)
        )
        if locked_po.status not in (
            PurchaseOrder.Status.DRAFT,
            PurchaseOrder.Status.APPROVED,
            PurchaseOrder.Status.ORDERED,
        ):
            raise InvalidStateTransitionError(
                f"Cannot cancel order in terminal status '{locked_po.status}'."
            )
        before_status = locked_po.status
        locked_po.status = PurchaseOrder.Status.CANCELLED
        locked_po.save(update_fields=["status", "updated_at"])
        AuditService.log_event(
            organization=locked_po.organization,
            actor=actor,
            action="PO_CANCELLED",
            entity_type="PurchaseOrder",
            entity_id=locked_po.id,
            before_state={"status": before_status},
            after_state={"status": locked_po.status},
        )
        return locked_po
