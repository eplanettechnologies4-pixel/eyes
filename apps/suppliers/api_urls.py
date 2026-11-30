from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import PurchaseOrderViewSet, SupplierViewSet

router = DefaultRouter()
router.register("suppliers", SupplierViewSet, basename="supplier")
router.register("purchase-orders", PurchaseOrderViewSet, basename="purchase-order")

urlpatterns = [path("", include(router.urls))]
