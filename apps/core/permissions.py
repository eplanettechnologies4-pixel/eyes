from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission


ACTION_METHOD_MAP = {
    "GET": "view",
    "HEAD": "view",
    "OPTIONS": "view",
    "POST": "create",
    "PUT": "edit",
    "PATCH": "edit",
    "DELETE": "delete",
}


class ModulePermission(BasePermission):
    """Enforces RolePermission matrix on DRF ViewSets/APIViews."""

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser:
            return True

        module = getattr(view, "module_name", None)
        if not module:
            return True

        action_map = getattr(view, "permission_action_map", {})
        view_action = getattr(view, "action", None)
        if view_action and view_action in action_map:
            perm_action = action_map[view_action]
        else:
            perm_action = ACTION_METHOD_MAP.get(request.method, "view")

        return user.has_module_perm(module, perm_action)


class ModulePermissionMixin(LoginRequiredMixin):
    """Enforces RolePermission matrix on Django template views."""

    module_name: str | None = None
    required_action: str = "view"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if self.module_name and not request.user.has_module_perm(self.module_name, self.required_action):
            raise PermissionDenied("You do not have permission to access this module.")
        return super().dispatch(request, *args, **kwargs)
