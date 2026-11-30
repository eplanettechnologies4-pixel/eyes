from decimal import Decimal
from django.db import models

from apps.core.models import BaseModel, TimestampedSoftDeleteModel


class Clinic(TimestampedSoftDeleteModel):
    name = models.CharField(max_length=200)
    logo = models.ImageField(upload_to="clinic/logos/", null=True, blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, default="Lahore")
    phone = models.CharField(max_length=30, blank=True)
    whatsapp = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    website = models.URLField(blank=True)
    opening_hours = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def settings(self):
        obj = self.clinic_clinicsettings_items.filter(is_deleted=False).first()
        if obj is None:
            obj = ClinicSettings.objects.create(clinic=self)
        return obj


class Branch(BaseModel):
    name = models.CharField(max_length=150)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    is_main = models.BooleanField(default=False)

    class Meta:
        ordering = ["-is_main", "name"]
        verbose_name_plural = "Branches"

    def __str__(self):
        return f"{self.clinic.name} - {self.name}"


class ClinicSettings(BaseModel):
    PRINT_SIZE_CHOICES = [
        ("A4", "A4"),
        ("A5", "A5"),
        ("80mm", "80mm Thermal"),
    ]
    STOCK_DEDUCT_CHOICES = [
        ("CONFIRMED", "On Order Confirmed (New/Processing)"),
        ("DELIVERED", "On Order Delivered"),
    ]

    currency = models.CharField(max_length=10, default="PKR")
    date_format = models.CharField(max_length=20, default="d M Y")
    time_format = models.CharField(max_length=20, default="h:i A")
    patient_id_prefix = models.CharField(max_length=10, default="VC")
    invoice_prefix = models.CharField(max_length=10, default="INV")
    receipt_prefix = models.CharField(max_length=10, default="RCP")
    default_appointment_minutes = models.PositiveIntegerField(default=20)
    default_consultation_fee = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("1500.00"))
    tax_enabled = models.BooleanField(default=False)
    default_tax_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    max_discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("20.00"))
    allow_negative_stock = models.BooleanField(default=False)
    stock_deduct_on = models.CharField(max_length=20, choices=STOCK_DEDUCT_CHOICES, default="CONFIRMED")
    token_reset_per_doctor = models.BooleanField(default=False)
    prescription_header = models.TextField(blank=True)
    prescription_footer = models.TextField(
        blank=True,
        default="Please bring this prescription on your next visit. Emergency: Contact clinic reception.",
    )
    print_size = models.CharField(max_length=10, choices=PRINT_SIZE_CHOICES, default="A4")
    signature_image = models.ImageField(upload_to="clinic/signatures/", null=True, blank=True)

    class Meta:
        verbose_name_plural = "Clinic Settings"

    def __str__(self):
        return f"Settings for {self.clinic.name}"


class NumberSequence(BaseModel):
    key = models.CharField(max_length=64, db_index=True)
    year = models.IntegerField(db_index=True)
    last_value = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["clinic", "key", "year"], name="uniq_clinic_seq_key_year"),
        ]

    def __str__(self):
        return f"{self.clinic.name} | {self.key} ({self.year}): {self.last_value}"
