from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import QueueTokenViewSet

router = DefaultRouter()
router.register("queue", QueueTokenViewSet, basename="queue")

urlpatterns = [path("", include(router.urls))]
