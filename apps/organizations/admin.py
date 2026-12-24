"""Tech-admin panel for managing tenant Organizations and their Memberships."""

from __future__ import annotations

from django.contrib import admin
from django.db.models import Count, QuerySet
from django.http import HttpRequest

from apps.organizations.models import Membership, Organization


class MembershipInline(admin.TabularInline):  # type: ignore[type-arg]
    model = Membership
    extra = 0
    fields = ("user", "role", "is_active", "created_at")
    readonly_fields = fields
    autocomplete_fields = ("user",)

    def has_add_permission(self, request: HttpRequest, obj: Organization | None = None) -> bool:
        return False

    def has_delete_permission(
        self,
        request: HttpRequest,
        obj: Organization | None = None,
    ) -> bool:
        return False


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = (
        "name",
        "slug",
        "currency",
        "is_active",
        "members_count",
        "warehouses_count",
        "products_count",
        "created_at",
    )
    list_filter = ("is_active", "currency")
    search_fields = ("name", "slug")
    readonly_fields = ("id", "created_at", "updated_at")
    inlines = [MembershipInline]
    actions = ("block_organizations", "unblock_organizations")

    def get_queryset(self, request: HttpRequest) -> QuerySet[Organization]:
        return (
            super()
            .get_queryset(request)
            .annotate(
                _members_count=Count("memberships", distinct=True),
                _warehouses_count=Count("warehouses", distinct=True),
                _products_count=Count("products", distinct=True),
            )
        )

    @admin.display(description="Użytkownicy", ordering="_members_count")
    def members_count(self, obj: Organization) -> int:
        return int(getattr(obj, "_members_count", 0))

    @admin.display(description="Magazyny", ordering="_warehouses_count")
    def warehouses_count(self, obj: Organization) -> int:
        return int(getattr(obj, "_warehouses_count", 0))

    @admin.display(description="Produkty", ordering="_products_count")
    def products_count(self, obj: Organization) -> int:
        return int(getattr(obj, "_products_count", 0))

    @admin.action(description="Zablokuj wybrane firmy (is_active=False)")
    def block_organizations(
        self,
        request: HttpRequest,
        queryset: QuerySet[Organization],
    ) -> None:
        queryset.update(is_active=False)

    @admin.action(description="Odblokuj wybrane firmy (is_active=True)")
    def unblock_organizations(
        self,
        request: HttpRequest,
        queryset: QuerySet[Organization],
    ) -> None:
        queryset.update(is_active=True)
