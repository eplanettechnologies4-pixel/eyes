import django_filters

from .models import Appointment


class AppointmentFilter(django_filters.FilterSet):
    date = django_filters.DateFilter(field_name="date")
    date_from = django_filters.DateFilter(field_name="date", lookup_expr="gte")
    date_to = django_filters.DateFilter(field_name="date", lookup_expr="lte")
    doctor = django_filters.UUIDFilter(field_name="doctor_id")
    patient = django_filters.UUIDFilter(field_name="patient_id")
    status = django_filters.CharFilter(field_name="status")
    appointment_type = django_filters.CharFilter(field_name="appointment_type")

    class Meta:
        model = Appointment
        fields = ["date", "date_from", "date_to", "doctor", "patient", "status", "appointment_type"]
