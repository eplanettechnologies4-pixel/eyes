from rest_framework import serializers

from .models import MedicineCatalog, Prescription, PrescriptionItem


class MedicineCatalogSerializer(serializers.ModelSerializer):
    class Meta:
        model = MedicineCatalog
        fields = ["id", "name", "generic_name", "strength", "form", "manufacturer", "default_dosage", "is_active"]


class PrescriptionItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PrescriptionItem
        fields = ["id", "medicine", "medicine_name", "strength", "dosage", "frequency", "duration", "instructions", "quantity"]


class PrescriptionSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    patient_code = serializers.CharField(source="patient.patient_id", read_only=True)
    doctor_name = serializers.CharField(source="doctor.full_name", read_only=True)
    items = PrescriptionItemSerializer(many=True, required=False)

    class Meta:
        model = Prescription
        fields = [
            "id",
            "prescription_number",
            "visit",
            "patient",
            "patient_name",
            "patient_code",
            "doctor",
            "doctor_name",
            "type",
            "lens_type",
            "od_sph",
            "od_cyl",
            "od_axis",
            "od_add",
            "od_prism",
            "os_sph",
            "os_cyl",
            "os_axis",
            "os_add",
            "os_prism",
            "pd_distance",
            "pd_near",
            "lens_recommendation",
            "frame_recommendation",
            "instructions",
            "follow_up_date",
            "doctor_notes",
            "signed_at",
            "items",
            "created_at",
        ]
        read_only_fields = ["prescription_number", "signed_at", "created_at"]
