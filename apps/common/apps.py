from typing import Any

from django.apps import AppConfig

_ADMIN_APP_LABELS: dict[str, dict[str, str]] = {
    "organizations": {
        "pl": "1. Firmy i Role",
        "uk": "1. Фірми та ролі",
    },
    "accounts": {
        "pl": "2. Konta użytkowników",
        "uk": "2. Акаунти користувачів",
    },
    "audit": {
        "pl": "3. Audyt i Bezpieczeństwo",
        "uk": "3. Аудит і безпека",
    },
}

_ADMIN_MODEL_LABELS: dict[str, dict[str, str]] = {
    "Organization": {
        "pl": "Organizacje (Firmy)",
        "uk": "Організації (Фірми)",
    },
    "CustomUser": {
        "pl": "Konta użytkowników",
        "uk": "Користувачі платформи",
    },
    "AuditLog": {
        "pl": "Dziennik audytu",
        "uk": "Журнал аудиту",
    },
}


class CommonConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.common"

    def ready(self) -> None:
        from django.contrib import admin

        if getattr(admin.site, "_sf_bilingual_patched", False):
            return

        original_get_app_list = admin.site.get_app_list

        def bilingual_get_app_list(
            request: Any,
            app_label: str | None = None,
        ) -> list[dict[str, Any]]:
            app_list = original_get_app_list(request, app_label=app_label)
            lang = "uk" if getattr(request, "LANGUAGE_CODE", "pl").startswith("uk") else "pl"
            for app in app_list:
                label = app.get("app_label", "")
                if label in _ADMIN_APP_LABELS:
                    app["name"] = _ADMIN_APP_LABELS[label][lang]
                for model in app.get("models", []):
                    obj_name = model.get("object_name", "")
                    if obj_name in _ADMIN_MODEL_LABELS:
                        model["name"] = _ADMIN_MODEL_LABELS[obj_name][lang]
            return app_list

        admin.site.site_url = None
        admin.site.get_app_list = bilingual_get_app_list  # type: ignore[method-assign]
        admin.site._sf_bilingual_patched = True  # type: ignore[attr-defined]
