"""DRF views for Warehouse CRUD and read-only StockBalance listing."""

from __future__ import annotations

from typing import Any

from django.db.models import QuerySet
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, generics, viewsets

from apps.common.pagination import StandardResultsSetPagination
from apps.organizations.permissions import IsOrgManagerOrReadOnly, IsOrgViewer
from apps.warehouses.filters import StockBalanceFilter
from apps.warehouses.models import StockBalance, Warehouse
from apps.warehouses.serializers import StockBalanceSerializer, WarehouseSerializer


class WarehouseViewSet(viewsets.ModelViewSet[Warehouse]):
    """CRUD ViewSet for organization-scoped warehouses."""

    queryset = Warehouse.objects.none()
    serializer_class = WarehouseSerializer
    permission_classes = (IsOrgManagerOrReadOnly,)
    pagination_class = StandardResultsSetPagination
    filter_backends = (DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter)
    filterset_fields = ("is_active",)
    search_fields = ("name", "code")
    ordering_fields = ("name", "code", "created_at")
    ordering = ("name",)

    def get_queryset(self) -> QuerySet[Warehouse]:
        return Warehouse.objects.for_org(self.request.organization)  # type: ignore[attr-defined]

    def perform_create(self, serializer: Any) -> None:
        serializer.save(organization=self.request.organization)  # type: ignore[attr-defined]


class StockBalanceListView(generics.ListAPIView[StockBalance]):
    """Read-only list of stock balances with N+1 protection and low_stock filter."""

    queryset = StockBalance.objects.none()
    serializer_class = StockBalanceSerializer
    permission_classes = (IsOrgViewer,)
    pagination_class = StandardResultsSetPagination
    filter_backends = (DjangoFilterBackend, filters.OrderingFilter)
    filterset_class = StockBalanceFilter
    ordering_fields = ("quantity", "updated_at")
    ordering = ("warehouse__name", "product__name")

    def get_queryset(self) -> QuerySet[StockBalance]:
        return StockBalance.objects.for_org(self.request.organization).select_related(  # type: ignore[attr-defined]
            "warehouse", "product", "product__category"
        )
