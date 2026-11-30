from django.db import transaction
from django.utils import timezone

from apps.clinic.services import get_clinic_settings, next_sequence_value
from apps.core.audit import log_audit
from apps.core.exceptions import BusinessRuleError
from .models import QueueToken


@transaction.atomic
def create_queue_token(
    *,
    clinic,
    patient,
    doctor,
    visit_type: str = "Walk-in",
    priority: str = "Normal",
    appointment=None,
    token_date=None,
    user=None,
) -> QueueToken:
    token_date = token_date or timezone.localdate()
    settings_obj = get_clinic_settings(clinic)
    date_key = int(token_date.strftime("%Y%m%d"))
    seq_key = f"token:{doctor.pk}" if settings_obj.token_reset_per_doctor else "token"
    token_num = next_sequence_value(clinic, seq_key, year=date_key)

    token = QueueToken.objects.create(
        clinic=clinic,
        date=token_date,
        token_number=token_num,
        patient=patient,
        appointment=appointment,
        doctor=doctor,
        visit_type=visit_type,
        priority=priority,
        status="Waiting",
        check_in_time=timezone.now(),
        created_by=user,
        updated_by=user,
    )
    log_audit(action="create", model="QueueToken", object_id=str(token.pk), user=user, clinic=clinic)
    return token


@transaction.atomic
def call_next_token(clinic, doctor=None, *, user=None) -> QueueToken:
    qs = QueueToken.objects.select_for_update().filter(
        clinic=clinic,
        date=timezone.localdate(),
        status="Waiting",
        is_deleted=False,
    )
    if doctor:
        qs = qs.filter(doctor=doctor)
    # Priority ordering: Emergency -> Urgent -> Normal, then token_number
    tokens = list(qs)
    if not tokens:
        raise BusinessRuleError("No waiting patients in queue.")
    prio_rank = {"Emergency": 0, "Urgent": 1, "Normal": 2}
    tokens.sort(key=lambda t: (prio_rank.get(t.priority, 2), t.token_number))
    token = tokens[0]
    token.status = "Called"
    token.called_time = timezone.now()
    token.updated_by = user
    token.save(update_fields=["status", "called_time", "updated_by", "updated_at"])
    log_audit(action="call_token", model="QueueToken", object_id=str(token.pk), user=user, clinic=clinic)
    return token


@transaction.atomic
def start_consultation_for_token(token: QueueToken, *, user=None):
    from apps.consultation.services import start_visit_from_token

    if token.status in ("Completed", "Cancelled"):
        raise BusinessRuleError(f"Cannot start consultation for token in '{token.status}' state.")

    token.status = "In Consultation"
    if not token.called_time:
        token.called_time = timezone.now()
    token.start_time = timezone.now()
    token.updated_by = user
    token.save(update_fields=["status", "called_time", "start_time", "updated_by", "updated_at"])

    if token.appointment:
        token.appointment.status = "In Consultation"
        token.appointment.save(update_fields=["status", "updated_at"])

    visit = start_visit_from_token(token, user=user)
    return token, visit
