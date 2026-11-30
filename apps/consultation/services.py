from decimal import Decimal
from django.db import transaction
from django.utils import timezone

from apps.clinic.services import generate_formatted_number, get_clinic_settings
from apps.core.audit import log_audit
from .models import Visit


@transaction.atomic
def create_visit(clinic, *, patient, doctor, appointment=None, queue_token=None, user=None, **extra) -> Visit:
    visit_number = generate_formatted_number(clinic, "visit", "VIS", pad=6)
    visit = Visit.objects.create(
        clinic=clinic,
        visit_number=visit_number,
        patient=patient,
        doctor=doctor,
        appointment=appointment,
        queue_token=queue_token,
        status=extra.pop("status", "In Progress"),
        created_by=user,
        updated_by=user,
        **extra,
    )
    log_audit(action="create", model="Visit", object_id=str(visit.pk), user=user, clinic=clinic)
    return visit


@transaction.atomic
def start_visit_from_token(token, *, user=None) -> Visit:
    existing = getattr(token, "visit", None)
    if existing and not existing.is_deleted:
        return existing
    return create_visit(
        token.clinic,
        patient=token.patient,
        doctor=token.doctor,
        appointment=token.appointment,
        queue_token=token,
        visit_date=token.date,
        status="In Progress",
        user=user,
    )


@transaction.atomic
def complete_visit(visit: Visit, *, follow_up_date=None, create_invoice: bool = True, user=None) -> dict:
    from apps.billing.services import create_invoice as create_invoice_svc
    from apps.followups.services import create_followup_record
    from apps.notifications.services import notify_role

    if follow_up_date:
        visit.follow_up_date = follow_up_date

    visit.status = "Completed"
    visit.completed_at = timezone.now()
    visit.updated_by = user
    visit.save()

    if visit.queue_token and visit.queue_token.status != "Completed":
        visit.queue_token.status = "Completed"
        visit.queue_token.end_time = timezone.now()
        visit.queue_token.save(update_fields=["status", "end_time", "updated_at"])

    if visit.appointment and visit.appointment.status != "Completed":
        visit.appointment.status = "Completed"
        visit.appointment.save(update_fields=["status", "updated_at"])

    invoice = visit.invoices.filter(is_deleted=False).first()
    if create_invoice and invoice is None:
        settings_obj = get_clinic_settings(visit.clinic)
        fee = visit.doctor.consultation_fee or settings_obj.default_consultation_fee or Decimal("1500.00")
        invoice = create_invoice_svc(
            clinic=visit.clinic,
            patient=visit.patient,
            doctor=visit.doctor,
            visit=visit,
            items=[
                {
                    "category": "Consultation",
                    "description": f"Consultation - {visit.doctor.full_name}",
                    "quantity": 1,
                    "unit_price": fee,
                    "discount": Decimal("0.00"),
                }
            ],
            user=user,
        )

    followup = None
    if visit.follow_up_date:
        diag_names = list(
            visit.diagnoses.filter(is_deleted=False).values_list("diagnosis__name", flat=True)
        )
        followup = create_followup_record(
            clinic=visit.clinic,
            patient=visit.patient,
            doctor=visit.doctor,
            visit=visit,
            follow_up_date=visit.follow_up_date,
            diagnosis_summary=", ".join(diag_names),
            user=user,
        )

    notify_role(
        clinic=visit.clinic,
        role_name="Receptionist",
        notif_type="consultation_completed",
        title=f"Consultation completed: {visit.patient.full_name}",
        message=f"Visit {visit.visit_number} is ready for billing.",
        link_url=f"/billing/invoices/{invoice.pk}/" if invoice else f"/patients/{visit.patient_id}/",
    )
    log_audit(action="complete", model="Visit", object_id=str(visit.pk), user=user, clinic=visit.clinic)
    return {"visit": visit, "invoice_id": str(invoice.pk) if invoice else None, "followup_id": str(followup.pk) if followup else None}
