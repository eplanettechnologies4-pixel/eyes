from decimal import Decimal
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.core.models import BaseModel


class Expense(BaseModel):
    CATEGORY_CHOICES = [
        ("Rent", "Rent"),
        ("Salaries", "Salaries"),
        ("Electricity", "Electricity"),
        ("Internet", "Internet"),
        ("Medical Supplies", "Medical Supplies"),
        ("Optical Purchases", "Optical Purchases"),
        ("Maintenance", "Maintenance"),
        ("Marketing", "Marketing"),
        ("Miscellaneous", "Miscellaneous"),
    ]
    METHOD_CHOICES = [
        ("Cash", "Cash"),
        ("Bank Transfer", "Bank Transfer"),
        ("Card", "Card"),
        ("JazzCash", "JazzCash"),
        ("Easypaisa", "Easypaisa"),
    ]

    expense_id = models.CharField(max_length=32, db_index=True)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default="Miscellaneous", db_index=True)
    description = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    date = models.DateField(default=timezone.localdate, db_index=True)
    paid_to = models.CharField(max_length=150, blank=True)
    payment_method = models.CharField(max_length=30, choices=METHOD_CHOICES, default="Cash")
    receipt_file = models.FileField(upload_to="expenses/receipts/", null=True, blank=True)
    cash_register_day = models.ForeignKey(
        "cashregister.CashRegisterDay",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="expenses",
    )

    class Meta:
        ordering = ["-date", "-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["clinic", "expense_id"], name="uniq_expense_id_per_clinic"),
            models.CheckConstraint(check=Q(amount__gt=Decimal("0.00")), name="chk_expense_amount_gt_0"),
        ]

    def __str__(self):
        return f"{self.expense_id} - {self.category} (PKR {self.amount})"
