import re
from django.db import transaction
from django.db.models import Q

from apps.clinic.services import generate_formatted_number, get_clinic_settings
from apps.core.audit import log_audit
from apps.core.exceptions import BusinessRuleError
from .models import Patient, PatientMedicalHistory


def normalize_phone(phone: str) -> str:
    return re.sub(r"[^0-9]", "", phone or "")


def find_duplicate_patients(clinic, *, phone="", cnic="", full_name="", date_of_birth=None, exclude_id=None):
    qs = Patient.objects.for_clinic(clinic)
    if exclude_id:
        qs = qs.exclude(pk=exclude_id)

    conditions = Q()
    clean_phone = normalize_phone(phone)
    if clean_phone and len(clean_phone) >= 7:
        # Match either formatted or digits suffix
        conditions |= Q(phone__icontains=clean_phone[-10:]) | Q(phone=phone)
    if cnic and cnic.strip():
        conditions |= Q(cnic__iexact=cnic.strip())
    if full_name and date_of_birth:
        conditions |= Q(full_name__iexact=full_name.strip(), date_of_birth=date_of_birth)

    if not conditions:
        return Patient.objects.none()
    return qs.filter(conditions).distinct()[:5]


@transaction.atomic
def create_patient(clinic, patient_data: dict, medical_data: dict | None = None, *, user=None) -> Patient:
    allow_duplicate = bool(patient_data.pop("confirm_not_duplicate", False))
    dups = find_duplicate_patients(
        clinic,
        phone=patient_data.get("phone", ""),
        cnic=patient_data.get("cnic", ""),
        full_name=patient_data.get("full_name", ""),
        date_of_birth=patient_data.get("date_of_birth"),
    )
    if not allow_duplicate and dups.exists():
        first = dups.first()
        raise BusinessRuleError(
            f"Possible duplicate patient found: {first.patient_id} ({first.full_name}, {first.phone}).",
            code="duplicate_patient",
            fields={"phone": [f"Matches existing patient {first.patient_id} ({first.full_name})."]},
        )

    settings_obj = get_clinic_settings(clinic)
    patient_id = generate_formatted_number(clinic, "patient", settings_obj.patient_id_prefix, pad=6)

    patient = Patient.objects.create(
        clinic=clinic,
        patient_id=patient_id,
        created_by=user,
        updated_by=user,
        **patient_data,
    )
    PatientMedicalHistory.objects.create(
        clinic=clinic,
        patient=patient,
        created_by=user,
        updated_by=user,
        **(medical_data or {}),
    )
    log_audit(action="create", model="Patient", object_id=str(patient.pk), user=user, clinic=clinic)
    return patient
