from django.conf import settings


def clinic_context(request):
    clinic = None
    clinic_settings = None
    unread_notifications = 0

    user = getattr(request, "user", None)
    if user and user.is_authenticated:
        clinic = getattr(user, "clinic", None)
        if clinic:
            clinic_settings = getattr(clinic, "settings", None)
        try:
            from apps.notifications.models import Notification

            unread_notifications = Notification.objects.filter(
                user=user, is_read=False, is_deleted=False
            ).count()
        except Exception:
            unread_notifications = 0

    return {
        "APP_MODE": getattr(settings, "APP_MODE", "demo"),
        "current_clinic": clinic,
        "clinic_settings": clinic_settings,
        "unread_notifications_count": unread_notifications,
    }
