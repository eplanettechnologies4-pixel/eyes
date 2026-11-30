from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import FollowUpViewSet

router = DefaultRouter()
router.register("followups", FollowUpViewSet, basename="followup")

urlpatterns = [path("", include(router.urls))]
