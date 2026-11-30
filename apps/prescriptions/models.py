from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class MedicineCatalog(BaseModel):
    FORM_CHOICES = [
        ("Eye Drops", "Eye Drops"),
        ("Eye Ointment", "Eye Ointment"),
        ("Tablet", "Tablet"),
        ("Capsule", "Capsule"),
        ("Syrup", "Syrup"),
        ("Gel", "Eye Gel"),
    ]

    name = models.CharField(max_length=150, db_index=True)
    generic_name = models.CharField(max_length=150, blank=True)
    strength = models.CharField(max_length=60, blank=True)
    form = models.CharField(max_length=40, choices=FORM_CHOICES, default="Eye Drops")
    manufacturer = models.CharField(max_length=120, blank=True)
    default_dosage = models.CharField(max_length=150, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.strength})" if self.strength else self.name


class Prescription(BaseModel):
    TYPE_CHOICES = [
        ("Optical", "Optical"),
        ("Medicine", "Medicine"),
        ("Both", "Both"),
    ]
    LENS_TYPE_CHOICES = [
        ("Distance", "Distance"),
        ("Reading", "Reading"),
        ("Bifocal", "Bifocal"),
        ("Progressive", "Progressive"),
    ]

    prescription_number = models.CharField(max_length=32, db_index=True)
    visit = models.ForeignKey("consultation.Visit", on_delete=models.PROTECT, related_name="prescriptions", null=True, blank=True)
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="prescriptions")
    doctor = models.ForeignKey("staff.Doctor", on_delete=models.PROTECT, related_name="prescriptions")
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, default="Both")
    lens_type = models.CharField(max_length=20, choices=LENS_TYPE_CHOICES, default="Distance", blank=True)

    od_sph = models.CharField(max_length=16, blank=True)
    od_cyl = models.CharField(max_length=16, blank=True)
    od_axis = models.CharField(max_length=16, blank=True)
    od_add = models.CharField(max_length=16, blank=True)
    od_prism = models.CharField(max_length=16, blank=True)

    os_sph = models.CharField(max_length=16, blank=True)
    os_cyl = models.CharField(max_length=16, blank=True)
    os_axis = models.CharField(max_length=16, blank=True)
    os_add = models.CharField(max_length=16, blank=True)
    os_prism = models.CharField(max_length=16, blank=True)

    pd_distance = models.CharField(max_length=16, blank=True)
    pd_near = models.CharField(max_length=16, blank=True)
    lens_recommendation = models.CharField(max_length=200, blank=True)
    frame_recommendation = models.CharField(max_length=200, blank=True)
    instructions = models.TextField(blank=True)
    follow_up_date = models.DateField(null=True, blank=True)
    doctor_notes = models.TextField(blank=True)
    signed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["clinic", "prescription_number"], name="uniq_rx_number_per_clinic"),
        ]

    def __str__(self):
        return f"{self.prescription_number} - {self.patient.full_name}"


class PrescriptionItem(BaseModel):
    prescription = models.ForeignKey(Prescription, on_delete=models.CASCADE, related_name="items")
    medicine = models.ForeignKey(MedicineCatalog, on_delete=models.SET_NULL, null=True, blank=True, related_name="prescription_items")
    medicine_name = models.CharField(max_length=200)
    strength = models.CharField(max_length=60, blank=True)
    dosage = models.CharField(max_length=120, blank=True)
    frequency = models.CharField(max_length=120, blank=True)
    duration = models.CharField(max_length=120, blank=True)
    instructions = models.CharField(max_length=255, blank=True)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.medicine_name} ({self.dosage})"
