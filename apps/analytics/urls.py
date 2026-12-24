"""URL routing for /api/v1/analytics/ endpoints."""

from django.urls import path

from apps.analytics.views import (
    AnalyticsSummaryView,
    ExportJobCreateView,
    ExportJobDetailView,
    ExportJobDownloadView,
    LowStockAnalyticsView,
    TopMovingAnalyticsView,
    ValuationByWarehouseView,
)

urlpatterns = [
    path("summary/", AnalyticsSummaryView.as_view(), name="analytics-summary"),
    path("low-stock/", LowStockAnalyticsView.as_view(), name="analytics-low-stock"),
    path("top-moving/", TopMovingAnalyticsView.as_view(), name="analytics-top-moving"),
    path(
        "valuation-by-warehouse/",
        ValuationByWarehouseView.as_view(),
        name="analytics-valuation-by-warehouse",
    ),
    path("exports/", ExportJobCreateView.as_view(), name="analytics-export-create"),
    path("exports/<uuid:job_id>/", ExportJobDetailView.as_view(), name="analytics-export-detail"),
    path(
        "exports/<uuid:job_id>/download/",
        ExportJobDownloadView.as_view(),
        name="analytics-export-download",
    ),
]
