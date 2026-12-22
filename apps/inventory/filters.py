"""Filters for StockMovement ledger listing."""

from __future__ import annotations

import django_filters
from django.db.models import Q, QuerySet

from apps.inventory.models import StockMovement


class StockMovementFilter(django_filters.FilterSet):
    """Filter movements by type, product, warehouse (source or target), and date range."""

    warehouse = django_filters.UUIDFilter(method="filter_warehouse")
    date_from = django_filters.IsoDateTimeFilter(field_name="created_at", lookup_expr="gte")
    date_to = django_filters.IsoDateTimeFilter(field_name="created_at", lookup_expr="lte")

    class Meta:
        model = StockMovement
        fields = ("movement_type", "product", "warehouse", "date_from", "date_to")

    def filter_warehouse(
        self,
        queryset: QuerySet[StockMovement],
        name: str,
        value: object,
    ) -> QuerySet[StockMovement]:
        return queryset.filter(Q(source_warehouse_id=value) | Q(target_warehouse_id=value))
