from datetime import datetime, time, timedelta
from django.db import transaction

from apps.core.audit import log_audit
from apps.core.exceptions import BusinessRuleError
from apps.staff.models import DoctorSchedule
from .models import Appointment


def compute_end_time(appt_date, start_time: time, duration_minutes: int) -> time:
    return (datetime.combine(appt_date, start_time) + timedelta(minutes=duration_minutes)).time()


def get_free_slots(clinic, doctor, appt_date, duration_minutes: int = 20) -> list[str]:
    weekday = appt_date.weekday()
    schedule = DoctorSchedule.objects.filter(
        clinic=clinic, doctor=doctor, weekday=weekday, is_working=True, is_deleted=False
    ).first()
    start_t = schedule.start_time if schedule else time(9, 0)
    end_t = schedule.end_time if schedule else time(17, 0)
    step = schedule.slot_minutes if schedule else duration_minutes

    booked = list(
        Appointment.objects.for_clinic(clinic)
        .filter(doctor=doctor, date=appt_date)
        .exclude(status__in=["Cancelled", "No Show"])
        .values_list("start_time", "end_time")
    )

    slots = []
    cursor = datetime.combine(appt_date, start_t)
    end_dt = datetime.combine(appt_date, end_t)
    while cursor + timedelta(minutes=step) <= end_dt:
        slot_start = cursor.time()
        slot_end = (cursor + timedelta(minutes=step)).time()
        conflict = any(b_start < slot_end and b_end > slot_start for b_start, b_end in booked)
        if not conflict:
            slots.append(slot_start.strftime("%H:%M"))
        cursor += timedelta(minutes=step)
    return slots


def ensure_no_overlap(clinic, doctor, appt_date, start_time, end_time, *, exclude_id=None):
    qs = (
        Appointment.objects.for_clinic(clinic)
        .filter(doctor=doctor, date=appt_date, start_time__lt=end_time, end_time__gt=start_time)
        .exclude(status__in=["Cancelled", "No Show"])
    )
    if exclude_id:
        qs = qs.exclude(pk=exclude_id)
    conflict = qs.first()
    if conflict:
        free = get_free_slots(clinic, doctor, appt_date)[:5]
        suggestion = f" Free slots: {', '.join(free)}." if free else ""
        raise BusinessRuleError(
            f"{doctor.full_name} is already booked {conflict.start_time:%H:%M}-{conflict.end_time:%H:%M}.{suggestion}",
            code="appointment_conflict",
            fields={"start_time": [f"Overlaps with {conflict.start_time:%H:%M}-{conflict.end_time:%H:%M}."]},
        )


@transaction.atomic
def create_appointment(clinic, data: dict, *, user=None) -> Appointment:
    doctor = data["doctor"]
    appt_date = data["date"]
    start_time = data["start_time"]
    duration = int(data.get("duration_minutes") or 20)
    end_time = compute_end_time(appt_date, start_time, duration)

    ensure_no_overlap(clinic, doctor, appt_date, start_time, end_time)
    appt = Appointment.objects.create(
        clinic=clinic,
        end_time=end_time,
        created_by=user,
        updated_by=user,
        **data,
    )
    log_audit(action="create", model="Appointment", object_id=str(appt.pk), user=user, clinic=clinic)
    return appt


@transaction.atomic
def reschedule_appointment(appt: Appointment, *, new_date, new_start_time, new_duration=None, user=None) -> Appointment:
    duration = int(new_duration or appt.duration_minutes)
    new_end_time = compute_end_time(new_date, new_start_time, duration)
    ensure_no_overlap(appt.clinic, appt.doctor, new_date, new_start_time, new_end_time, exclude_id=appt.pk)

    appt.date = new_date
    appt.start_time = new_start_time
    appt.duration_minutes = duration
    appt.end_time = new_end_time
    appt.status = "Scheduled"
    appt.updated_by = user
    appt.save()
    log_audit(action="reschedule", model="Appointment", object_id=str(appt.pk), user=user, clinic=appt.clinic)
    return appt


@transaction.atomic
def check_in_appointment(appt: Appointment, *, user=None):
    from apps.queue.services import create_queue_token

    if appt.status in ("Cancelled", "No Show", "Completed"):
        raise BusinessRuleError(f"Cannot check in an appointment with status '{appt.status}'.")

    existing = getattr(appt, "queue_token", None)
    if existing and not existing.is_deleted:
        return existing

    token = create_queue_token(
        clinic=appt.clinic,
        patient=appt.patient,
        doctor=appt.doctor,
        visit_type=appt.appointment_type,
        priority=appt.priority,
        appointment=appt,
        token_date=appt.date,
        user=user,
    )
    appt.status = "Checked In"
    appt.updated_by = user
    appt.save(update_fields=["status", "updated_by", "updated_at"])
    log_audit(action="check_in", model="Appointment", object_id=str(appt.pk), user=user, clinic=appt.clinic)
    return token
