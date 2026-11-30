from rest_framework import serializers

from .models import DiagnosisCatalog, EyeExamination, VisitDiagnosis


class DiagnosisCatalogSerializer(serializers.ModelSerializer):
    class Meta:
        model = DiagnosisCatalog
        fields = ["id", "code", "name", "category", "is_active"]


class VisitDiagnosisSerializer(serializers.ModelSerializer):
    diagnosis_name = serializers.CharField(source="diagnosis.name", read_only=True)
    diagnosis_code = serializers.CharField(source="diagnosis.code", read_only=True)

    class Meta:
        model = VisitDiagnosis
        fields = ["id", "visit", "diagnosis", "diagnosis_name", "diagnosis_code", "is_primary", "notes"]


class EyeExaminationSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    patient_code = serializers.CharField(source="patient.patient_id", read_only=True)
    doctor_name = serializers.CharField(source="doctor.full_name", read_only=True)
    visit_number = serializers.CharField(source="visit.visit_number", read_only=True)

    class Meta:
        model = EyeExamination
        fields = "__all__"
        read_only_fields = ["id", "clinic", "created_at", "updated_at", "created_by", "updated_by", "is_deleted", "deleted_at", "deleted_by"]
