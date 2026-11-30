from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import MedicineCatalogViewSet, PrescriptionViewSet

router = DefaultRouter()
router.register("prescriptions", PrescriptionViewSet, basename="prescription")
router.register("medicines", MedicineCatalogViewSet, basename="medicine")

urlpatterns = [path("", include(router.urls))]
