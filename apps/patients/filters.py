import django_filters

from .models import Patient


class PatientFilter(django_filters.FilterSet):
    gender = django_filters.CharFilter(field_name="gender")
    doctor = django_filters.UUIDFilter(field_name="assigned_doctor_id")
    city = django_filters.CharFilter(field_name="city", lookup_expr="icontains")
    status = django_filters.CharFilter(field_name="status")
    registered_from = django_filters.DateFilter(field_name="registration_date", lookup_expr="gte")
    registered_to = django_filters.DateFilter(field_name="registration_date", lookup_expr="lte")

    class Meta:
        model = Patient
        fields = ["gender", "doctor", "city", "status", "registered_from", "registered_to"]
