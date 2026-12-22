"""Filters for StockBalance read-only endpoint."""

from __future__ import annotations

import django_filters
from django.db.models import F, QuerySet

from apps.warehouses.models import StockBalance


class StockBalanceFilter(django_filters.FilterSet):
    """Filter stock balances by warehouse, product, or low_stock=true."""

    low_stock = django_filters.BooleanFilter(method="filter_low_stock")

    class Meta:
        model = StockBalance
        fields = ("warehouse", "product", "low_stock")

    def filter_low_stock(
        self,
        queryset: QuerySet[StockBalance],
        name: str,
        value: bool,
    ) -> QuerySet[StockBalance]:
        if value:
            return queryset.filter(quantity__lte=F("product__min_stock_level"))
        return queryset
