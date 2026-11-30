from django.db import transaction

from .constants import DEFAULT_ROLE_MATRIX, MODULES
from .models import AccessLog, Role, RolePermission


@transaction.atomic
def ensure_clinic_roles(clinic=None) -> dict[str, Role]:
    """Ensure all 5 default roles and their permission rows exist for a clinic."""
    roles = {}
    for role_name, perm_map in DEFAULT_ROLE_MATRIX.items():
        role, _ = Role.objects.get_or_create(
            clinic=clinic,
            name=role_name,
            defaults={"description": f"Default {role_name} role"},
        )
        roles[role_name] = role
        for module_key, _ in MODULES:
            allowed_actions = perm_map.get(module_key, [])
            RolePermission.objects.get_or_create(
                role=role,
                module=module_key,
                defaults={
                    "can_view": "view" in allowed_actions,
                    "can_create": "create" in allowed_actions,
                    "can_edit": "edit" in allowed_actions,
                    "can_delete": "delete" in allowed_actions,
                    "can_print": "print" in allowed_actions,
                    "can_export": "export" in allowed_actions,
                    "can_discount": "discount" in allowed_actions,
                    "can_refund": "refund" in allowed_actions,
                    "can_manage_payments": "manage_payments" in allowed_actions,
                },
            )
    return roles


def record_access_log(user, action: str, request=None):
    ip = None
    ua = ""
    if request is not None:
        xff = request.META.get("HTTP_X_FORWARDED_FOR", "")
        ip = xff.split(",")[0].strip() if xff else request.META.get("REMOTE_ADDR")
        ua = (request.META.get("HTTP_USER_AGENT") or "")[:500]
        if user and getattr(user, "is_authenticated", False) and ip:
            user.last_login_ip = ip
            user.save(update_fields=["last_login_ip"])
    AccessLog.objects.create(
        clinic=getattr(user, "clinic", None),
        user=user if getattr(user, "is_authenticated", False) else None,
        action=action,
        ip=ip,
        user_agent=ua,
    )
