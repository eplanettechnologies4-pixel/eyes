from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import DiagnosisCatalogViewSet, EyeExaminationViewSet

router = DefaultRouter()
router.register("examinations", EyeExaminationViewSet, basename="examination")
router.register("diagnoses", DiagnosisCatalogViewSet, basename="diagnosis")

urlpatterns = [path("", include(router.urls))]
