from django.db import transaction

from apps.clinic.services import generate_formatted_number
from apps.core.audit import log_audit
from apps.followups.services import create_followup_record
from .models import Prescription, PrescriptionItem


@transaction.atomic
def create_prescription(clinic, data: dict, items: list[dict] | None = None, *, user=None) -> Prescription:
    rx_number = generate_formatted_number(clinic, "prescription", "RX", pad=6)
    rx = Prescription.objects.create(
        clinic=clinic,
        prescription_number=rx_number,
        created_by=user,
        updated_by=user,
        **data,
    )
    for item in items or []:
        PrescriptionItem.objects.create(
            clinic=clinic,
            prescription=rx,
            created_by=user,
            updated_by=user,
            **item,
        )
    if rx.follow_up_date:
        create_followup_record(
            clinic=clinic,
            patient=rx.patient,
            doctor=rx.doctor,
            visit=rx.visit,
            follow_up_date=rx.follow_up_date,
            diagnosis_summary=rx.lens_recommendation or "Prescription follow-up",
            user=user,
        )
    log_audit(action="create", model="Prescription", object_id=str(rx.pk), user=user, clinic=clinic)
    return rx
