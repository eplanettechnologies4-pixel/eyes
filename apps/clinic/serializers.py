from rest_framework import serializers

from .models import Branch, Clinic, ClinicSettings


class ClinicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Clinic
        fields = [
            "id",
            "name",
            "logo",
            "address",
            "city",
            "phone",
            "whatsapp",
            "email",
            "website",
            "opening_hours",
            "is_active",
        ]


class BranchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Branch
        fields = ["id", "name", "address", "phone", "is_main"]


class ClinicSettingsSerializer(serializers.ModelSerializer):
    clinic_profile = ClinicSerializer(source="clinic", read_only=True)

    class Meta:
        model = ClinicSettings
        fields = [
            "id",
            "clinic_profile",
            "currency",
            "date_format",
            "time_format",
            "patient_id_prefix",
            "invoice_prefix",
            "receipt_prefix",
            "default_appointment_minutes",
            "default_consultation_fee",
            "tax_enabled",
            "default_tax_percent",
            "max_discount_percent",
            "allow_negative_stock",
            "stock_deduct_on",
            "token_reset_per_doctor",
            "prescription_header",
            "prescription_footer",
            "print_size",
            "signature_image",
        ]
