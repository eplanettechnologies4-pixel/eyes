from decimal import Decimal
from django.conf import settings
from django.db import models
from django.db.models import Q, Sum
from django.utils import timezone

from apps.core.models import BaseModel


class Invoice(BaseModel):
    STATUS_CHOICES = [
        ("Paid", "Paid"),
        ("Partially Paid", "Partially Paid"),
        ("Unpaid", "Unpaid"),
        ("Cancelled", "Cancelled"),
        ("Refunded", "Refunded"),
    ]

    invoice_number = models.CharField(max_length=32, db_index=True)
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="invoices")
    doctor = models.ForeignKey("staff.Doctor", on_delete=models.SET_NULL, null=True, blank=True, related_name="invoices")
    visit = models.ForeignKey("consultation.Visit", on_delete=models.SET_NULL, null=True, blank=True, related_name="invoices")
    invoice_date = models.DateField(default=timezone.localdate, db_index=True)
    category_summary = models.CharField(max_length=255, blank=True)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    grand_total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default="Unpaid", db_index=True)
    cancelled_reason = models.CharField(max_length=255, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-invoice_date", "-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["clinic", "invoice_number"], name="uniq_invoice_number_per_clinic"),
            models.CheckConstraint(check=Q(subtotal__gte=0), name="chk_invoice_subtotal_gte_0"),
            models.CheckConstraint(check=Q(discount_amount__gte=0), name="chk_invoice_disc_gte_0"),
            models.CheckConstraint(check=Q(grand_total__gte=0), name="chk_invoice_total_gte_0"),
        ]

    @property
    def paid_amount(self) -> Decimal:
        paid = self.payments.filter(is_deleted=False).aggregate(t=Sum("amount"))["t"] or Decimal("0.00")
        refunded = self.refunds.filter(is_deleted=False).aggregate(t=Sum("amount"))["t"] or Decimal("0.00")
        return max(Decimal("0.00"), paid - refunded)

    @property
    def balance(self) -> Decimal:
        if self.status in ("Cancelled", "Refunded"):
            return Decimal("0.00")
        return max(Decimal("0.00"), self.grand_total - self.paid_amount)

    def __str__(self):
        return f"{self.invoice_number} - {self.patient.full_name}"


class InvoiceItem(BaseModel):
    CATEGORY_CHOICES = [
        ("Consultation", "Consultation"),
        ("Eye Examination", "Eye Examination"),
        ("Diagnostic Tests", "Diagnostic Tests"),
        ("Medicines", "Medicines"),
        ("Optical Products", "Optical Products"),
        ("Other Services", "Other Services"),
    ]

    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="items")
    category = models.CharField(max_length=40, choices=CATEGORY_CHOICES, default="Consultation")
    description = models.CharField(max_length=255)
    product = models.ForeignKey("inventory.Product", on_delete=models.SET_NULL, null=True, blank=True, related_name="invoice_items")
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    discount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    line_total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    def save(self, *args, **kwargs):
        self.line_total = max(Decimal("0.00"), (Decimal(self.quantity) * self.unit_price) - self.discount)
        super().save(*args, **kwargs)


class Payment(BaseModel):
    METHOD_CHOICES = [
        ("Cash", "Cash"),
        ("Card", "Card"),
        ("Bank Transfer", "Bank Transfer"),
        ("JazzCash", "JazzCash"),
        ("Easypaisa", "Easypaisa"),
        ("Other", "Other"),
    ]

    receipt_number = models.CharField(max_length=32, db_index=True)
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="payments")
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=30, choices=METHOD_CHOICES, default="Cash", db_index=True)
    reference_no = models.CharField(max_length=120, blank=True)
    paid_at = models.DateTimeField(default=timezone.now, db_index=True)
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="payments_received"
    )
    cash_register_day = models.ForeignKey(
        "cashregister.CashRegisterDay", on_delete=models.PROTECT, null=True, blank=True, related_name="payments"
    )
    idempotency_key = models.CharField(max_length=80, blank=True, db_index=True)

    class Meta:
        ordering = ["-paid_at"]
        constraints = [
            models.UniqueConstraint(fields=["clinic", "receipt_number"], name="uniq_receipt_number_per_clinic"),
            models.CheckConstraint(check=Q(amount__gt=0), name="chk_payment_amount_gt_0"),
        ]

    def __str__(self):
        return f"{self.receipt_number} - PKR {self.amount}"


class Refund(BaseModel):
    METHOD_CHOICES = Payment.METHOD_CHOICES

    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name="refunds", null=True, blank=True)
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="refunds")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    reason = models.CharField(max_length=255)
    method = models.CharField(max_length=30, choices=METHOD_CHOICES, default="Cash")
    refunded_at = models.DateTimeField(default=timezone.now)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="refunds_approved"
    )
    refunded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="refunds_processed"
    )

    class Meta:
        ordering = ["-refunded_at"]
        constraints = [
            models.CheckConstraint(check=Q(amount__gt=0), name="chk_refund_amount_gt_0"),
        ]
