from rest_framework import serializers

from .models import Invoice, InvoiceItem, Payment, Refund


class InvoiceItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvoiceItem
        fields = ["id", "category", "description", "product", "quantity", "unit_price", "discount", "line_total"]
        read_only_fields = ["line_total"]


class PaymentSerializer(serializers.ModelSerializer):
    invoice_number = serializers.CharField(source="invoice.invoice_number", read_only=True)
    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    received_by_name = serializers.CharField(source="received_by.display_name", read_only=True)

    class Meta:
        model = Payment
        fields = [
            "id",
            "receipt_number",
            "invoice",
            "invoice_number",
            "patient",
            "patient_name",
            "amount",
            "method",
            "reference_no",
            "paid_at",
            "received_by_name",
        ]


class RefundSerializer(serializers.ModelSerializer):
    class Meta:
        model = Refund
        fields = ["id", "payment", "invoice", "amount", "reason", "method", "refunded_at"]


class InvoiceSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    patient_code = serializers.CharField(source="patient.patient_id", read_only=True)
    patient_phone = serializers.CharField(source="patient.phone", read_only=True)
    doctor_name = serializers.CharField(source="doctor.full_name", read_only=True)
    paid_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    balance = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    items = InvoiceItemSerializer(many=True)
    payments = PaymentSerializer(many=True, read_only=True)
    refunds = RefundSerializer(many=True, read_only=True)

    class Meta:
        model = Invoice
        fields = [
            "id",
            "invoice_number",
            "patient",
            "patient_name",
            "patient_code",
            "patient_phone",
            "doctor",
            "doctor_name",
            "visit",
            "invoice_date",
            "category_summary",
            "subtotal",
            "discount_amount",
            "discount_percent",
            "tax_amount",
            "grand_total",
            "paid_amount",
            "balance",
            "status",
            "cancelled_reason",
            "notes",
            "items",
            "payments",
            "refunds",
        ]
        read_only_fields = ["invoice_number", "category_summary", "subtotal", "tax_amount", "grand_total", "status"]
