"""URL routing for /api/v1/warehouses/ endpoints."""

from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.warehouses.views import StockBalanceListView, WarehouseViewSet

router = DefaultRouter()
router.register("", WarehouseViewSet, basename="warehouse")

urlpatterns = [
    path("balances/", StockBalanceListView.as_view(), name="stock-balance-list"),
    *router.urls,
]
