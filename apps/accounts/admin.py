"""Django admin registration for CustomUser."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.db.models import QuerySet
from django.http import HttpRequest

from apps.accounts.models import CustomUser
from apps.accounts.services import revoke_user_tokens


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ("email", "full_name", "is_active", "is_staff", "token_version", "created_at")
    list_filter = ("is_active", "is_staff")
    ordering = ("-created_at",)
    search_fields = ("email", "full_name")
    readonly_fields = ("id", "created_at", "updated_at", "last_login")
    actions = ("block_and_revoke_users",)

    @admin.action(description="Zablokuj konto i unieważnij wszystkie tokeny JWT")
    def block_and_revoke_users(
        self,
        request: HttpRequest,
        queryset: QuerySet[CustomUser],
    ) -> None:
        for user in queryset:
            user.is_active = False
            user.save(update_fields=["is_active", "updated_at"])
            revoke_user_tokens(user)

    fieldsets = (
        (None, {"fields": ("id", "email", "password")}),
        ("Profile", {"fields": ("full_name",)}),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "token_version",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Dates", {"fields": ("last_login", "created_at", "updated_at")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "full_name", "password1", "password2", "is_active", "is_staff"),
            },
        ),
    )
