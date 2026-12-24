"""DRF ViewSets for Suppliers and Purchase Orders with state machine actions."""

from __future__ import annotations

from typing import Any

from django.db.models import Prefetch, QuerySet
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import filters, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from apps.accounts.models import CustomUser
from apps.accounts.throttles import WriteUserRateThrottle
from apps.audit.services import AuditService
from apps.common.pagination import StandardResultsSetPagination
from apps.inventory.services import InventoryInvariantError
from apps.organizations.permissions import IsOrgManager, IsOrgManagerOrReadOnly
from apps.procurement.models import PurchaseOrder, PurchaseOrderItem, Supplier
from apps.procurement.serializers import PurchaseOrderSerializer, SupplierSerializer
from apps.procurement.services import InvalidStateTransitionError, ProcurementService


class SupplierViewSet(viewsets.ModelViewSet[Supplier]):
    """CRUD ViewSet for organization-scoped suppliers."""

    queryset = Supplier.objects.none()
    serializer_class = SupplierSerializer
    permission_classes = (IsOrgManagerOrReadOnly,)
    throttle_classes = (WriteUserRateThrottle,)
    pagination_class = StandardResultsSetPagination
    filter_backends = (DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter)
    filterset_fields = ("is_active",)
    search_fields = ("name", "email")
    ordering_fields = ("name", "created_at")
    ordering = ("name",)

    def get_queryset(self) -> QuerySet[Supplier]:
        return Supplier.objects.for_org(self.request.organization)  # type: ignore[attr-defined]

    def perform_create(self, serializer: Any) -> None:
        serializer.save(organization=self.request.organization)  # type: ignore[attr-defined]

    def perform_update(self, serializer: Any) -> None:
        instance = serializer.instance
        before = {"name": instance.name, "email": instance.email, "phone": instance.phone}
        updated = serializer.save()
        actor: CustomUser = self.request.user  # type: ignore[assignment]
        AuditService.log_event(
            organization=self.request.organization,  # type: ignore[attr-defined]
            actor=actor,
            action="SUPPLIER_UPDATED",
            entity_type="Supplier",
            entity_id=updated.id,
            before_state=before,
            after_state={"name": updated.name, "email": updated.email, "phone": updated.phone},
        )


class PurchaseOrderViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet[PurchaseOrder],
):
    """PurchaseOrder ViewSet with DRAFT-only edits and state machine transition actions."""

    queryset = PurchaseOrder.objects.none()
    serializer_class = PurchaseOrderSerializer
    permission_classes = (IsOrgManagerOrReadOnly,)
    throttle_classes = (WriteUserRateThrottle,)
    pagination_class = StandardResultsSetPagination
    filter_backends = (DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter)
    filterset_fields = ("status", "supplier", "warehouse")
    search_fields = ("order_number", "supplier__name")
    ordering_fields = ("created_at", "expected_date", "order_number")
    ordering = ("-created_at",)

    def get_queryset(self) -> QuerySet[PurchaseOrder]:
        return (
            PurchaseOrder.objects.for_org(self.request.organization)  # type: ignore[attr-defined]
            .select_related("supplier", "warehouse", "created_by")
            .prefetch_related(
                Prefetch(
                    "items",
                    queryset=PurchaseOrderItem.objects.select_related("product"),
                )
            )
        )

    def update(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        try:
            return super().update(request, *args, **kwargs)
        except InvalidStateTransitionError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_409_CONFLICT,
            )

    @extend_schema(request=None, responses={200: PurchaseOrderSerializer})
    @action(detail=True, methods=["post"], permission_classes=(IsOrgManager,))
    def approve(self, request: Request, pk: str | None = None) -> Response:
        po = self.get_object()
        actor: CustomUser = request.user  # type: ignore[assignment]
        try:
            updated = ProcurementService.approve_order(po=po, actor=actor)
        except InvalidStateTransitionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response(PurchaseOrderSerializer(updated).data, status=status.HTTP_200_OK)

    @extend_schema(request=None, responses={200: PurchaseOrderSerializer})
    @action(detail=True, methods=["post"], permission_classes=(IsOrgManager,))
    def order(self, request: Request, pk: str | None = None) -> Response:
        po = self.get_object()
        actor: CustomUser = request.user  # type: ignore[assignment]
        try:
            updated = ProcurementService.mark_ordered(po=po, actor=actor)
        except InvalidStateTransitionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response(PurchaseOrderSerializer(updated).data, status=status.HTTP_200_OK)

    @extend_schema(request=None, responses={200: PurchaseOrderSerializer})
    @action(detail=True, methods=["post"], permission_classes=(IsOrgManager,))
    def receive(self, request: Request, pk: str | None = None) -> Response:
        po = self.get_object()
        user: CustomUser = request.user  # type: ignore[assignment]
        try:
            updated = ProcurementService.receive_order(po=po, user=user)
        except (InvalidStateTransitionError, InventoryInvariantError) as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response(PurchaseOrderSerializer(updated).data, status=status.HTTP_200_OK)

    @extend_schema(request=None, responses={200: PurchaseOrderSerializer})
    @action(detail=True, methods=["post"], permission_classes=(IsOrgManager,))
    def cancel(self, request: Request, pk: str | None = None) -> Response:
        po = self.get_object()
        actor: CustomUser = request.user  # type: ignore[assignment]
        try:
            updated = ProcurementService.cancel_order(po=po, actor=actor)
        except InvalidStateTransitionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response(PurchaseOrderSerializer(updated).data, status=status.HTTP_200_OK)
