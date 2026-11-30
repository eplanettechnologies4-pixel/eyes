from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import BranchViewSet, ClinicSettingsAPIView

router = DefaultRouter()
router.register("branches", BranchViewSet, basename="branch")

urlpatterns = [
    path("settings/", ClinicSettingsAPIView.as_view(), name="api-clinic-settings"),
    path("", include(router.urls)),
]
