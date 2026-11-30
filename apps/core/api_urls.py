from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import AuditLogViewSet, DailyCronAPIView, HealthCheckAPIView

router = DefaultRouter()
router.register("audit-logs", AuditLogViewSet, basename="audit-log")

urlpatterns = [
    path("health/", HealthCheckAPIView.as_view(), name="api-health"),
    path("internal/cron/daily/", DailyCronAPIView.as_view(), name="api-cron-daily"),
    path("", include(router.urls)),
]
