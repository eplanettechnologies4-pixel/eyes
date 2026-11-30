from django.db import transaction
from django.utils import timezone

from .models import ClinicSettings, NumberSequence


def get_clinic_settings(clinic) -> ClinicSettings:
    obj, _ = ClinicSettings.objects.get_or_create(clinic=clinic, is_deleted=False)
    return obj


@transaction.atomic
def next_sequence_value(clinic, key: str, year: int | None = None) -> int:
    """Safely increment and return the next gapless sequence number for a clinic."""
    if year is None:
        year = timezone.localdate().year

    seq, _ = NumberSequence.all_objects.select_for_update().get_or_create(
        clinic=clinic,
        key=key,
        year=year,
        defaults={"last_value": 0, "is_deleted": False},
    )
    seq.last_value += 1
    seq.save(update_fields=["last_value", "updated_at"])
    return seq.last_value


def generate_formatted_number(clinic, key: str, prefix: str, *, year: int | None = None, pad: int = 6) -> str:
    if year is None:
        year = timezone.localdate().year
    val = next_sequence_value(clinic, key=key, year=year)
    return f"{prefix}-{year}-{val:0{pad}d}"
