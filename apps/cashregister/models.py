from decimal import Decimal
from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class CashRegisterDay(BaseModel):
    STATUS_CHOICES = [("Open", "Open"), ("Closed", "Closed")]

    date = models.DateField(default=timezone.localdate, db_index=True)
    opening_cash = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    expected_cash = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    actual_cash = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    discrepancy = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    total_cash_received = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    total_card = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    total_digital = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    total_expenses = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    total_refunds = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    total_deposits = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="Open", db_index=True)
    opened_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="cash_days_opened"
    )
    closed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="cash_days_closed"
    )
    closed_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-date"]
        constraints = [
            models.UniqueConstraint(fields=["clinic", "date"], name="uniq_cash_register_clinic_date"),
        ]

    def __str__(self):
        return f"Cash Register {self.date} ({self.status})"


class CashDeposit(BaseModel):
    day = models.ForeignKey(CashRegisterDay, on_delete=models.PROTECT, related_name="deposits")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    bank = models.CharField(max_length=120)
    reference = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ["-created_at"]


class CashAdjustment(BaseModel):
    day = models.ForeignKey(CashRegisterDay, on_delete=models.PROTECT, related_name="adjustments")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    reason = models.CharField(max_length=255)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="cash_adjustments_approved"
    )

    class Meta:
        ordering = ["-created_at"]
