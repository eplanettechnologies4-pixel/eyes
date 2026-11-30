from .middleware import get_current_ip, get_current_user, get_current_user_agent
from .models import AuditLog


def log_audit(
    *,
    action: str,
    model: str,
    object_id: str = "",
    before: dict | None = None,
    after: dict | None = None,
    user=None,
    clinic=None,
):
    """Write an immutable audit entry without raising on background contexts."""
    resolved_user = user or get_current_user()
    if clinic is None and resolved_user is not None:
        clinic = getattr(resolved_user, "clinic", None)
    return AuditLog.objects.create(
        clinic=clinic,
        user=resolved_user if getattr(resolved_user, "is_authenticated", False) else None,
        action=action,
        model=model,
        object_id=str(object_id or ""),
        before=before,
        after=after,
        ip=get_current_ip(),
        user_agent=get_current_user_agent(),
    )
