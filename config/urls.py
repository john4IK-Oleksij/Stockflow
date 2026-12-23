"""Root URL configuration for StockFlow."""

from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

from apps.common import error_views
from apps.common.views import HealthCheckView

handler400 = "apps.common.error_views.error_400"
handler403 = "apps.common.error_views.error_403"
handler404 = "apps.common.error_views.error_404"
handler500 = "apps.common.error_views.error_500"

urlpatterns = [
    path("", TemplateView.as_view(template_name="index.html"), name="frontend-index"),
    path("i18n/", include("django.conf.urls.i18n")),
    path("error/<int:code>/", error_views.error_preview, name="error-preview"),
    path("admin/", admin.site.urls),
    path("healthz/", HealthCheckView.as_view(), name="healthz"),
    # OpenAPI / Swagger
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    # API v1
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/organizations/", include("apps.organizations.urls")),
    path("api/v1/catalog/", include("apps.catalog.urls")),
    path("api/v1/warehouses/", include("apps.warehouses.urls")),
    path("api/v1/inventory/", include("apps.inventory.urls")),
    path("api/v1/procurement/", include("apps.procurement.urls")),
    path("api/v1/audit/", include("apps.audit.urls")),
    path("api/v1/analytics/", include("apps.analytics.urls")),
]
