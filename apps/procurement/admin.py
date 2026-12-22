"""Django admin registration for Supplier, PurchaseOrder, and PurchaseOrderItem."""

from django.contrib import admin

from apps.procurement.models import PurchaseOrder, PurchaseOrderItem, Supplier


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ("name", "organization", "email", "phone", "is_active")
    list_filter = ("organization", "is_active")
    search_fields = ("name", "email")
    readonly_fields = ("id", "created_at", "updated_at")


class PurchaseOrderItemInline(admin.TabularInline):  # type: ignore[type-arg]
    model = PurchaseOrderItem
    extra = 0
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ("order_number", "organization", "supplier", "warehouse", "status", "created_at")
    list_filter = ("organization", "status")
    search_fields = ("order_number", "supplier__name")
    readonly_fields = ("id", "received_at", "created_at", "updated_at")
    inlines = [PurchaseOrderItemInline]
