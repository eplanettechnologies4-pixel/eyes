from rest_framework import serializers

from .models import CashAdjustment, CashDeposit, CashRegisterDay


class CashDepositSerializer(serializers.ModelSerializer):
    class Meta:
        model = CashDeposit
        fields = ["id", "amount", "bank", "reference", "created_at"]


class CashAdjustmentSerializer(serializers.ModelSerializer):
    approved_by_name = serializers.CharField(source="approved_by.display_name", read_only=True)

    class Meta:
        model = CashAdjustment
        fields = ["id", "amount", "reason", "approved_by_name", "created_at"]


class CashRegisterDaySerializer(serializers.ModelSerializer):
    opened_by_name = serializers.CharField(source="opened_by.display_name", read_only=True)
    closed_by_name = serializers.CharField(source="closed_by.display_name", read_only=True)
    deposits = CashDepositSerializer(many=True, read_only=True)
    adjustments = CashAdjustmentSerializer(many=True, read_only=True)

    class Meta:
        model = CashRegisterDay
        fields = [
            "id",
            "date",
            "opening_cash",
            "expected_cash",
            "actual_cash",
            "discrepancy",
            "total_cash_received",
            "total_card",
            "total_digital",
            "total_expenses",
            "total_refunds",
            "total_deposits",
            "status",
            "opened_by_name",
            "closed_by_name",
            "closed_at",
            "notes",
            "deposits",
            "adjustments",
        ]
