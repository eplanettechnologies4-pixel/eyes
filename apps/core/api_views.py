from django.conf import settings
from django.db import connection
from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from .exceptions import api_success
from .models import AuditLog
from .permissions import ModulePermission


class HealthCheckAPIView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        db_ok = True
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except Exception:
            db_ok = False
        return api_success(
            {
                "status": "ok" if db_ok else "degraded",
                "database": "connected" if db_ok else "error",
                "mode": getattr(settings, "APP_MODE", "demo"),
                "timestamp": timezone.now().isoformat(),
            }
        )


class DailyCronAPIView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return self._run(request)

    def post(self, request):
        return self._run(request)

    def _run(self, request):
        secret = getattr(settings, "CRON_SECRET", "")
        auth = request.headers.get("Authorization", "")
        if secret and auth != f"Bearer {secret}":
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("Invalid cron token.")

        from apps.notifications.services import generate_clinic_notifications

        total_created = generate_clinic_notifications()
        return api_success({"notifications_created": total_created}, message="Daily cron completed.")


class AuditLogSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "action",
            "model",
            "object_id",
            "before",
            "after",
            "ip",
            "username",
            "timestamp",
        ]


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditLogSerializer
    permission_classes = [ModulePermission]
    module_name = "settings"
    filterset_fields = ["action", "model"]
    search_fields = ["object_id", "model", "user__username"]
    ordering_fields = ["timestamp"]

    def get_queryset(self):
        clinic = getattr(self.request.user, "clinic", None)
        if clinic is None:
            return AuditLog.objects.none()
        return AuditLog.objects.filter(clinic=clinic).select_related("user")
