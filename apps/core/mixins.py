from rest_framework import viewsets

from .audit import log_audit
from .permissions import ModulePermission


class ClinicScopedQuerysetMixin:
    """Filters queryset to request.user.clinic unless no clinic field exists."""

    def get_clinic(self):
        return getattr(self.request.user, "clinic", None)

    def get_queryset(self):
        qs = super().get_queryset()
        clinic = self.get_clinic()
        if clinic is None:
            return qs.none()
        return qs.filter(clinic=clinic)


class BaseClinicModelViewSet(ClinicScopedQuerysetMixin, viewsets.ModelViewSet):
    """Standard clinic-scoped DRF ViewSet with RBAC and audit tracking."""

    permission_classes = [ModulePermission]
    module_name = None

    def perform_create(self, serializer):
        instance = serializer.save(
            clinic=self.get_clinic(),
            created_by=self.request.user,
            updated_by=self.request.user,
        )
        log_audit(
            action="create",
            model=instance.__class__.__name__,
            object_id=str(instance.pk),
            user=self.request.user,
            clinic=self.get_clinic(),
        )

    def perform_update(self, serializer):
        instance = serializer.save(updated_by=self.request.user)
        log_audit(
            action="update",
            model=instance.__class__.__name__,
            object_id=str(instance.pk),
            user=self.request.user,
            clinic=self.get_clinic(),
        )

    def perform_destroy(self, instance):
        if hasattr(instance, "soft_delete"):
            instance.soft_delete(user=self.request.user)
        else:
            instance.delete()
        log_audit(
            action="delete",
            model=instance.__class__.__name__,
            object_id=str(instance.pk),
            user=self.request.user,
            clinic=self.get_clinic(),
        )
