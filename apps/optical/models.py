from decimal import Decimal
from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class OpticalOrder(BaseModel):
    STATUS_CHOICES = [
        ("New", "New"),
        ("Processing", "Processing"),
        ("Quality Check", "Quality Check"),
        ("Ready", "Ready"),
        ("Delivered", "Delivered"),
        ("Cancelled", "Cancelled"),
    ]

    order_number = models.CharField(max_length=32, db_index=True)
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="optical_orders")
    prescription = models.ForeignKey(
        "prescriptions.Prescription",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="optical_orders",
    )
    doctor = models.ForeignKey("staff.Doctor", on_delete=models.SET_NULL, null=True, blank=True, related_name="optical_orders")
    order_date = models.DateField(default=timezone.localdate, db_index=True)
    expected_delivery = models.DateField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default="New", db_index=True)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    discount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    advance_paid = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    invoice = models.ForeignKey(
        "billing.Invoice",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="optical_orders",
    )
    stock_deducted = models.BooleanField(default=False)
    lens_specifications = models.JSONField(default=dict, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-order_date", "-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["clinic", "order_number"], name="uniq_optical_order_per_clinic"),
        ]

    def __str__(self):
        return f"{self.order_number} - {self.patient.full_name}"


class OpticalOrderItem(BaseModel):
    order = models.ForeignKey(OpticalOrder, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("inventory.Product", on_delete=models.PROTECT, null=True, blank=True, related_name="optical_order_items")
    description = models.CharField(max_length=255)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    discount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    line_total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    def save(self, *args, **kwargs):
        self.line_total = max(Decimal("0.00"), (Decimal(self.quantity) * self.unit_price) - self.discount)
        super().save(*args, **kwargs)


class OrderStatusHistory(BaseModel):
    order = models.ForeignKey(OpticalOrder, on_delete=models.CASCADE, related_name="status_history")
    from_status = models.CharField(max_length=30, blank=True)
    to_status = models.CharField(max_length=30)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    changed_at = models.DateTimeField(default=timezone.now)
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-changed_at"]
