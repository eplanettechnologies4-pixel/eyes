from rest_framework import serializers

from .models import QueueToken


class QueueTokenSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    patient_code = serializers.CharField(source="patient.patient_id", read_only=True)
    patient_phone = serializers.CharField(source="patient.phone", read_only=True)
    doctor_name = serializers.CharField(source="doctor.full_name", read_only=True)
    waiting_minutes = serializers.IntegerField(read_only=True)
    visit_id = serializers.SerializerMethodField()

    class Meta:
        model = QueueToken
        fields = [
            "id",
            "date",
            "token_number",
            "patient",
            "patient_name",
            "patient_code",
            "patient_phone",
            "appointment",
            "doctor",
            "doctor_name",
            "visit_type",
            "priority",
            "status",
            "check_in_time",
            "called_time",
            "start_time",
            "end_time",
            "waiting_minutes",
            "visit_id",
        ]

    def get_visit_id(self, obj):
        visit = getattr(obj, "visit", None)
        return str(visit.pk) if visit and not visit.is_deleted else None
