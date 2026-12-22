"""Django admin registration for Category and Product."""

from django.contrib import admin

from apps.catalog.models import Category, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ("name", "organization", "created_at")
    list_filter = ("organization",)
    search_fields = ("name",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ("sku", "name", "organization", "category", "unit", "is_active")
    list_filter = ("organization", "unit", "is_active")
    search_fields = ("sku", "name")
    readonly_fields = ("id", "created_at", "updated_at")
