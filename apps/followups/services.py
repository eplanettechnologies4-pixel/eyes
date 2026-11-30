from datetime import datetime
from django.db import transaction
from django.utils import timezone

from apps.appointments.services import create_appointment
from .models import FollowUp


def sync_followup_statuses(clinic=None):
    today = timezone.localdate()
    qs = FollowUp.objects.filter(is_deleted=False).exclude(status__in=["Completed", "Contacted"])
    if clinic is not None:
        qs = qs.filter(clinic=clinic)
    qs.filter(follow_up_date__lt=today).exclude(status="Overdue").update(status="Overdue")
    qs.filter(follow_up_date=today).exclude(status="Due Today").update(status="Due Today")
    qs.filter(follow_up_date__gt=today).exclude(status="Upcoming").update(status="Upcoming")


@transaction.atomic
def create_followup_record(
    *,
    clinic,
    patient,
    doctor,
    follow_up_date,
    visit=None,
    diagnosis_summary="",
    notes="",
    user=None,
) -> FollowUp:
    today = timezone.localdate()
    if follow_up_date < today:
        init_status = "Overdue"
    elif follow_up_date == today:
        init_status = "Due Today"
    else:
        init_status = "Upcoming"

    fu = FollowUp.objects.create(
        clinic=clinic,
        patient=patient,
        doctor=doctor,
        visit=visit,
        diagnosis_summary=diagnosis_summary[:255],
        follow_up_date=follow_up_date,
        status=init_status,
        notes=notes,
        created_by=user,
        updated_by=user,
    )
    return fu


@transaction.atomic
def book_appointment_from_followup(fu: FollowUp, *, appt_date, start_time_str: str, duration_minutes: int = 20, user=None):
    start_time = datetime.strptime(start_time_str[:5], "%H:%M").time()
    appt = create_appointment(
        fu.clinic,
        {
            "patient": fu.patient,
            "doctor": fu.doctor,
            "date": appt_date,
            "start_time": start_time,
            "duration_minutes": duration_minutes,
            "appointment_type": "Follow-up",
            "reason": fu.diagnosis_summary or "Scheduled follow-up",
            "source": "follow-up",
        },
        user=user,
    )
    fu.next_appointment = appt
    fu.status = "Completed"
    fu.updated_by = user
    fu.save(update_fields=["next_appointment", "status", "updated_by", "updated_at"])
    return appt
