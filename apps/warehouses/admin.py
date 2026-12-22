"""Django admin registration for Warehouse and read-only StockBalance."""

from django.contrib import admin
from django.http import HttpRequest

from apps.warehouses.models import StockBalance, Warehouse


@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ("code", "name", "organization", "is_active", "created_at")
    list_filter = ("organization", "is_active")
    search_fields = ("code", "name")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(StockBalance)
class StockBalanceAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ("warehouse", "product", "quantity", "organization", "updated_at")
    list_filter = ("organization", "warehouse")
    search_fields = ("product__sku", "product__name", "warehouse__code")
    readonly_fields = (
        "id",
        "organization",
        "warehouse",
        "product",
        "quantity",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: object = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: object = None) -> bool:
        return False
