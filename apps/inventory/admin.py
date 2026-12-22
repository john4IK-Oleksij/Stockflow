"""Django admin registration for StockMovement (read-only ledger)."""

from django.contrib import admin
from django.http import HttpRequest

from apps.inventory.models import StockMovement


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = (
        "movement_type",
        "product",
        "quantity",
        "source_warehouse",
        "target_warehouse",
        "organization",
        "performed_by",
        "created_at",
    )
    list_filter = ("organization", "movement_type")
    search_fields = ("product__sku", "product__name", "note")
    readonly_fields = (
        "id",
        "organization",
        "movement_type",
        "product",
        "source_warehouse",
        "target_warehouse",
        "quantity",
        "unit_cost",
        "reference_type",
        "reference_id",
        "note",
        "performed_by",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: object = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: object = None) -> bool:
        return False
