from rest_framework import serializers

from .models import Expense


class ExpenseSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source="created_by.display_name", read_only=True)

    class Meta:
        model = Expense
        fields = [
            "id",
            "expense_id",
            "category",
            "description",
            "amount",
            "date",
            "paid_to",
            "payment_method",
            "receipt_file",
            "created_by_name",
            "created_at",
        ]
        read_only_fields = ["expense_id", "created_at"]
