from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import DoctorViewSet, StaffProfileViewSet

router = DefaultRouter()
router.register("doctors", DoctorViewSet, basename="doctor")
router.register("staff", StaffProfileViewSet, basename="staff")

urlpatterns = [path("", include(router.urls))]
