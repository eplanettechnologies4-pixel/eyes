from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import OpticalOrderViewSet

router = DefaultRouter()
router.register("optical-orders", OpticalOrderViewSet, basename="optical-order")

urlpatterns = [path("", include(router.urls))]
