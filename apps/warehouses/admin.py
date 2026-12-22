"""Django admin registration for Warehouse and StockBalance."""

from django.contrib import admin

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
    readonly_fields = ("id", "created_at", "updated_at")
