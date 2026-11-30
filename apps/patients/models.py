from datetime import date
from decimal import Decimal
from django.db import models
from django.db.models import Q

from apps.core.models import BaseModel


class Patient(BaseModel):
    GENDER_CHOICES = [
        ("Male", "Male"),
        ("Female", "Female"),
        ("Other", "Other"),
    ]
    STATUS_CHOICES = [
        ("Active", "Active"),
        ("Inactive", "Inactive"),
    ]
    SOURCE_CHOICES = [
        ("Walk-in", "Walk-in"),
        ("Phone", "Phone"),
        ("Online", "Online"),
        ("Referral", "Doctor / Patient Referral"),
        ("Campaign", "Eye Camp / Campaign"),
    ]

    patient_id = models.CharField(max_length=32, db_index=True)
    full_name = models.CharField(max_length=200, db_index=True)
    father_husband_name = models.CharField(max_length=200, blank=True)
    gender = models.CharField(max_length=16, choices=GENDER_CHOICES, default="Male")
    date_of_birth = models.DateField(null=True, blank=True)
    cnic = models.CharField(max_length=20, blank=True, db_index=True)
    phone = models.CharField(max_length=30, db_index=True)
    whatsapp = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, default="Lahore", db_index=True)
    photo = models.ImageField(upload_to="patients/photos/", null=True, blank=True)
    registration_date = models.DateField(default=date.today, db_index=True)
    referred_by = models.CharField(max_length=150, blank=True)
    assigned_doctor = models.ForeignKey(
        "staff.Doctor",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_patients",
    )
    patient_source = models.CharField(max_length=30, choices=SOURCE_CHOICES, default="Walk-in")
    registration_notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Active", db_index=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["clinic", "patient_id"], name="uniq_patient_id_per_clinic"),
            models.UniqueConstraint(
                fields=["clinic", "cnic"],
                condition=Q(is_deleted=False) & ~Q(cnic=""),
                name="uniq_patient_cnic_per_clinic",
            ),
        ]
        indexes = [
            models.Index(fields=["clinic", "full_name"]),
            models.Index(fields=["clinic", "phone"]),
        ]

    def __str__(self):
        return f"{self.patient_id} - {self.full_name}"

    @property
    def age(self) -> int | None:
        if not self.date_of_birth:
            return None
        today = date.today()
        return (
            today.year
            - self.date_of_birth.year
            - ((today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))
        )

    @property
    def outstanding_balance(self) -> Decimal:
        total = Decimal("0.00")
        for inv in self.invoices.filter(is_deleted=False).exclude(status__in=["Cancelled", "Refunded"]):
            total += inv.balance
        return total


class PatientMedicalHistory(BaseModel):
    patient = models.OneToOneField(Patient, on_delete=models.CASCADE, related_name="medical_history")
    allergies = models.TextField(blank=True)
    diabetes_history = models.CharField(max_length=200, blank=True)
    bp_history = models.CharField(max_length=200, blank=True)
    previous_eye_surgery = models.TextField(blank=True)
    current_medications = models.TextField(blank=True)
    existing_eye_conditions = models.TextField(blank=True)
    previous_glasses = models.CharField(max_length=200, blank=True)
    medical_notes = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "Patient Medical Histories"

    def __str__(self):
        return f"Medical History: {self.patient.full_name}"
