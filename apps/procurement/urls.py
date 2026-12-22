"""URL routing for /api/v1/procurement/ endpoints."""

from rest_framework.routers import DefaultRouter

from apps.procurement.views import PurchaseOrderViewSet, SupplierViewSet

router = DefaultRouter()
router.register("suppliers", SupplierViewSet, basename="supplier")
router.register("orders", PurchaseOrderViewSet, basename="purchase-order")

urlpatterns = router.urls
