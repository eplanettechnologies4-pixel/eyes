from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class Visit(BaseModel):
    STATUS_CHOICES = [
        ("Open", "Open"),
        ("In Progress", "In Progress"),
        ("Billing Pending", "Billing Pending"),
        ("Completed", "Completed"),
        ("Cancelled", "Cancelled"),
    ]

    visit_number = models.CharField(max_length=32, db_index=True)
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="visits")
    doctor = models.ForeignKey("staff.Doctor", on_delete=models.PROTECT, related_name="visits")
    appointment = models.OneToOneField(
        "appointments.Appointment",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="visit",
    )
    queue_token = models.OneToOneField(
        "queue.QueueToken",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="visit",
    )
    visit_date = models.DateField(default=timezone.localdate, db_index=True)
    chief_complaint = models.TextField(blank=True)
    symptoms = models.TextField(blank=True)
    duration_of_symptoms = models.CharField(max_length=120, blank=True)
    history_of_present_illness = models.TextField(blank=True)
    clinical_notes = models.TextField(blank=True)
    treatment_plan = models.TextField(blank=True)
    doctor_notes = models.TextField(blank=True)
    follow_up_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default="Open", db_index=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-visit_date", "-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["clinic", "visit_number"], name="uniq_visit_number_per_clinic"),
        ]

    def __str__(self):
        return f"{self.visit_number} - {self.patient.full_name}"
