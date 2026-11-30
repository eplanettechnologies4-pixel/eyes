from rest_framework import serializers

from .models import FollowUp


class FollowUpSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    patient_code = serializers.CharField(source="patient.patient_id", read_only=True)
    patient_phone = serializers.CharField(source="patient.phone", read_only=True)
    patient_whatsapp = serializers.CharField(source="patient.whatsapp", read_only=True)
    doctor_name = serializers.CharField(source="doctor.full_name", read_only=True)
    computed_status = serializers.CharField(read_only=True)

    class Meta:
        model = FollowUp
        fields = [
            "id",
            "patient",
            "patient_name",
            "patient_code",
            "patient_phone",
            "patient_whatsapp",
            "visit",
            "doctor",
            "doctor_name",
            "diagnosis_summary",
            "follow_up_date",
            "status",
            "computed_status",
            "contacted_at",
            "notes",
            "next_appointment",
        ]
