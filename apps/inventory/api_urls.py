from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import ExpiringStockAPIView, ProductViewSet, StockActionAPIView, StockMovementViewSet, StockValuationAPIView

router = DefaultRouter()
router.register("products", ProductViewSet, basename="product")
router.register("stock/movements", StockMovementViewSet, basename="stock-movement")

urlpatterns = [
    path("stock/in/", StockActionAPIView.as_view(movement_type="STOCK_IN", sign=1), name="api-stock-in"),
    path("stock/out/", StockActionAPIView.as_view(movement_type="STOCK_OUT", sign=-1), name="api-stock-out"),
    path("stock/adjust/", StockActionAPIView.as_view(movement_type="ADJUSTMENT", require_reason=True), name="api-stock-adjust"),
    path("stock/supplier-return/", StockActionAPIView.as_view(movement_type="SUPPLIER_RETURN", sign=-1, require_reason=True), name="api-stock-return"),
    path("stock/valuation/", StockValuationAPIView.as_view(), name="api-stock-valuation"),
    path("stock/expiring/", ExpiringStockAPIView.as_view(), name="api-stock-expiring"),
    path("", include(router.urls)),
]
