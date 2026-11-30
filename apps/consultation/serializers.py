from rest_framework import serializers

from apps.examinations.serializers import VisitDiagnosisSerializer
from .models import Visit


class VisitSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    patient_code = serializers.CharField(source="patient.patient_id", read_only=True)
    doctor_name = serializers.CharField(source="doctor.full_name", read_only=True)
    diagnoses = VisitDiagnosisSerializer(many=True, read_only=True)

    class Meta:
        model = Visit
        fields = [
            "id",
            "visit_number",
            "patient",
            "patient_name",
            "patient_code",
            "doctor",
            "doctor_name",
            "appointment",
            "queue_token",
            "visit_date",
            "chief_complaint",
            "symptoms",
            "duration_of_symptoms",
            "history_of_present_illness",
            "clinical_notes",
            "treatment_plan",
            "doctor_notes",
            "follow_up_date",
            "status",
            "completed_at",
            "diagnoses",
            "created_at",
        ]
        read_only_fields = ["visit_number", "completed_at", "created_at"]
