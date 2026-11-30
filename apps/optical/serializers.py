from rest_framework import serializers

from .models import OpticalOrder, OpticalOrderItem, OrderStatusHistory


class OpticalOrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)

    class Meta:
        model = OpticalOrderItem
        fields = ["id", "product", "product_name", "description", "quantity", "unit_price", "discount", "line_total"]
        read_only_fields = ["line_total"]


class OrderStatusHistorySerializer(serializers.ModelSerializer):
    changed_by_name = serializers.CharField(source="changed_by.display_name", read_only=True)

    class Meta:
        model = OrderStatusHistory
        fields = ["id", "from_status", "to_status", "changed_by_name", "changed_at", "note"]


class OpticalOrderSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    patient_code = serializers.CharField(source="patient.patient_id", read_only=True)
    patient_phone = serializers.CharField(source="patient.phone", read_only=True)
    items = OpticalOrderItemSerializer(many=True)
    status_history = OrderStatusHistorySerializer(many=True, read_only=True)

    class Meta:
        model = OpticalOrder
        fields = [
            "id",
            "order_number",
            "patient",
            "patient_name",
            "patient_code",
            "patient_phone",
            "prescription",
            "doctor",
            "order_date",
            "expected_delivery",
            "delivered_at",
            "status",
            "subtotal",
            "discount",
            "total",
            "advance_paid",
            "balance",
            "invoice",
            "stock_deducted",
            "lens_specifications",
            "notes",
            "items",
            "status_history",
        ]
        read_only_fields = ["order_number", "subtotal", "total", "balance", "invoice", "stock_deducted", "delivered_at"]
