from rest_framework import serializers

from .models import Appointment


class AppointmentSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    patient_code = serializers.CharField(source="patient.patient_id", read_only=True)
    patient_phone = serializers.CharField(source="patient.phone", read_only=True)
    doctor_name = serializers.CharField(source="doctor.full_name", read_only=True)

    class Meta:
        model = Appointment
        fields = [
            "id",
            "patient",
            "patient_name",
            "patient_code",
            "patient_phone",
            "doctor",
            "doctor_name",
            "date",
            "start_time",
            "duration_minutes",
            "end_time",
            "appointment_type",
            "reason",
            "priority",
            "notes",
            "status",
            "source",
            "cancelled_reason",
            "created_at",
        ]
        read_only_fields = ["end_time", "created_at"]
