from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action

from apps.core.exceptions import api_success
from apps.core.mixins import ClinicScopedQuerysetMixin
from apps.core.permissions import ModulePermission
from .models import Notification
from .serializers import NotificationSerializer


class NotificationViewSet(ClinicScopedQuerysetMixin, viewsets.ReadOnlyModelViewSet):
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer
    permission_classes = [ModulePermission]
    module_name = "notifications"
    filterset_fields = ["type", "is_read"]

    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)

    def list(self, request, *args, **kwargs):
        res = super().list(request, *args, **kwargs)
        unread = self.get_queryset().filter(is_read=False).count()
        if isinstance(res.data, dict):
            res.data["unread_count"] = unread
        return res

    @action(detail=True, methods=["post"])
    def read(self, request, pk=None):
        notif = self.get_object()
        notif.is_read = True
        notif.read_at = timezone.now()
        notif.save(update_fields=["is_read", "read_at", "updated_at"])
        return api_success(NotificationSerializer(notif).data)

    @action(detail=False, methods=["post"], url_path="read-all")
    def read_all(self, request):
        self.get_queryset().filter(is_read=False).update(is_read=True, read_at=timezone.now())
        return api_success(message="All notifications marked as read.")
