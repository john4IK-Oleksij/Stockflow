import importlib

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"
    verbose_name = "2. Konta użytkowników"

    def ready(self) -> None:
        importlib.import_module("apps.accounts.authentication")
