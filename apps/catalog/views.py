"""DRF ViewSets for tenant-scoped Category and Product endpoints."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.db.models import DecimalField, QuerySet, Sum, Value
from django.db.models.functions import Coalesce
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets

from apps.accounts.models import CustomUser
from apps.accounts.throttles import WriteUserRateThrottle
from apps.audit.services import AuditService
from apps.catalog.models import Category, Product
from apps.catalog.serializers import CategorySerializer, ProductSerializer
from apps.common.pagination import StandardResultsSetPagination
from apps.organizations.permissions import IsOrgManagerOrReadOnly


class CategoryViewSet(viewsets.ModelViewSet[Category]):
    """CRUD ViewSet for organization-scoped product categories."""

    queryset = Category.objects.none()
    serializer_class = CategorySerializer
    permission_classes = (IsOrgManagerOrReadOnly,)
    throttle_classes = (WriteUserRateThrottle,)
    pagination_class = StandardResultsSetPagination
    filter_backends = (filters.SearchFilter, filters.OrderingFilter)
    search_fields = ("name",)
    ordering_fields = ("name", "created_at")
    ordering = ("name",)

    def get_queryset(self) -> QuerySet[Category]:
        return Category.objects.for_org(self.request.organization)  # type: ignore[attr-defined]

    def perform_create(self, serializer: Any) -> None:
        serializer.save(organization=self.request.organization)  # type: ignore[attr-defined]


class ProductViewSet(viewsets.ModelViewSet[Product]):
    """CRUD ViewSet for organization-scoped products with N+1 protection."""

    queryset = Product.objects.none()
    serializer_class = ProductSerializer
    permission_classes = (IsOrgManagerOrReadOnly,)
    throttle_classes = (WriteUserRateThrottle,)
    pagination_class = StandardResultsSetPagination
    filter_backends = (DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter)
    filterset_fields = ("category", "unit", "is_active")
    search_fields = ("sku", "name")
    ordering_fields = ("name", "created_at", "sku")
    ordering = ("name",)

    def perform_update(self, serializer: Any) -> None:
        instance = serializer.instance
        before = {"sku": instance.sku, "name": instance.name, "unit": instance.unit}
        updated = serializer.save()
        actor: CustomUser = self.request.user  # type: ignore[assignment]
        AuditService.log_event(
            organization=self.request.organization,  # type: ignore[attr-defined]
            actor=actor,
            action="PRODUCT_UPDATED",
            entity_type="Product",
            entity_id=updated.id,
            before_state=before,
            after_state={"sku": updated.sku, "name": updated.name, "unit": updated.unit},
        )

    def get_queryset(self) -> QuerySet[Product]:
        return (
            Product.objects.for_org(self.request.organization)  # type: ignore[attr-defined]
            .select_related("category")
            .annotate(
                total_stock=Coalesce(
                    Sum("balances__quantity"),
                    Value(Decimal("0.000")),
                    output_field=DecimalField(max_digits=14, decimal_places=3),
                )
            )
        )
