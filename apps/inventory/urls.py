"""URL routing for /api/v1/inventory/ endpoints."""

from rest_framework.routers import DefaultRouter

from apps.inventory.views import StockMovementViewSet

router = DefaultRouter()
router.register("movements", StockMovementViewSet, basename="stock-movement")

urlpatterns = router.urls
