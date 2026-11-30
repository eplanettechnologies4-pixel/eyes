from datetime import timedelta
from django.contrib.auth import get_user_model
from django.db.models import F
from django.utils import timezone

from apps.clinic.models import Clinic
from .models import Notification

User = get_user_model()


def notify_user(clinic, user, *, notif_type: str, title: str, message: str, link_url: str = ""):
    return Notification.objects.create(
        clinic=clinic,
        user=user,
        type=notif_type,
        title=title,
        message=message,
        link_url=link_url,
    )


def notify_role(clinic, role_name: str, *, notif_type: str, title: str, message: str, link_url: str = ""):
    users = User.objects.filter(clinic=clinic, role__name=role_name, is_active=True)
    for u in users:
        notify_user(clinic, u, notif_type=notif_type, title=title, message=message, link_url=link_url)


def generate_clinic_notifications(clinic=None) -> int:
    from apps.appointments.models import Appointment
    from apps.followups.models import FollowUp
    from apps.followups.services import sync_followup_statuses
    from apps.inventory.models import Product

    clinics = [clinic] if clinic else list(Clinic.objects.filter(is_active=True, is_deleted=False))
    today = timezone.localdate()
    created = 0

    for cl in clinics:
        sync_followup_statuses(cl)

        # Follow-ups due today or overdue
        due_fus = FollowUp.objects.for_clinic(cl).filter(status__in=["Due Today", "Overdue"]).select_related("patient")
        if due_fus.exists():
            title = f"{due_fus.count()} follow-up(s) due or overdue"
            if not Notification.objects.filter(clinic=cl, title=title, created_at__date=today).exists():
                notify_role(
                    cl,
                    "Receptionist",
                    notif_type="followup_due",
                    title=title,
                    message="Review patients due for follow-up contact today.",
                    link_url="/followups/",
                )
                created += 1

        # Low stock alerts
        low_products = Product.objects.for_clinic(cl).filter(stock_quantity__lte=F("minimum_stock"), is_active=True)
        if low_products.exists():
            title = f"{low_products.count()} inventory item(s) low on stock"
            if not Notification.objects.filter(clinic=cl, title=title, created_at__date=today).exists():
                notify_role(
                    cl,
                    "Optician",
                    notif_type="low_stock",
                    title=title,
                    message="Some frames, lenses, or supplies are at or below minimum stock.",
                    link_url="/inventory/",
                )
                created += 1

        # Expiring products within 30 days
        exp_products = Product.objects.for_clinic(cl).filter(
            expiry_date__isnull=False, expiry_date__lte=today + timedelta(days=30), is_active=True
        )
        if exp_products.exists():
            title = f"{exp_products.count()} product(s) expiring within 30 days"
            if not Notification.objects.filter(clinic=cl, title=title, created_at__date=today).exists():
                notify_role(
                    cl,
                    "Admin",
                    notif_type="expiring_stock",
                    title=title,
                    message="Check expiring clinic supplies and eye drops.",
                    link_url="/inventory/",
                )
                created += 1

        # Today's scheduled appointments
        appts_today = Appointment.objects.for_clinic(cl).filter(date=today, status__in=["Scheduled", "Confirmed"])
        if appts_today.exists():
            title = f"{appts_today.count()} appointment(s) scheduled for today"
            if not Notification.objects.filter(clinic=cl, title=title, created_at__date=today).exists():
                notify_role(
                    cl,
                    "Receptionist",
                    notif_type="upcoming_appointments",
                    title=title,
                    message="View today's appointment schedule and prepare check-ins.",
                    link_url="/appointments/",
                )
                created += 1

    return created
