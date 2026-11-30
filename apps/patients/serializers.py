from rest_framework import serializers

from .models import Patient, PatientMedicalHistory


class PatientMedicalHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = PatientMedicalHistory
        fields = [
            "id",
            "allergies",
            "diabetes_history",
            "bp_history",
            "previous_eye_surgery",
            "current_medications",
            "existing_eye_conditions",
            "previous_glasses",
            "medical_notes",
            "updated_at",
        ]


class PatientSerializer(serializers.ModelSerializer):
    age = serializers.IntegerField(read_only=True)
    assigned_doctor_name = serializers.CharField(source="assigned_doctor.full_name", read_only=True)
    outstanding_balance = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    medical_history = PatientMedicalHistorySerializer(required=False)
    confirm_not_duplicate = serializers.BooleanField(write_only=True, required=False, default=False)
    last_visit_date = serializers.SerializerMethodField()

    class Meta:
        model = Patient
        fields = [
            "id",
            "patient_id",
            "full_name",
            "father_husband_name",
            "gender",
            "date_of_birth",
            "age",
            "cnic",
            "phone",
            "whatsapp",
            "email",
            "address",
            "city",
            "photo",
            "registration_date",
            "referred_by",
            "assigned_doctor",
            "assigned_doctor_name",
            "patient_source",
            "registration_notes",
            "status",
            "outstanding_balance",
            "last_visit_date",
            "medical_history",
            "confirm_not_duplicate",
            "created_at",
        ]
        read_only_fields = ["patient_id", "created_at"]

    def get_last_visit_date(self, obj):
        latest = obj.visits.filter(is_deleted=False).order_by("-visit_date").first()
        return latest.visit_date.isoformat() if latest else None


class PatientBriefSerializer(serializers.ModelSerializer):
    age = serializers.IntegerField(read_only=True)

    class Meta:
        model = Patient
        fields = ["id", "patient_id", "full_name", "phone", "gender", "age", "city", "status"]
