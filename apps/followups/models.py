from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class FollowUp(BaseModel):
    STATUS_CHOICES = [
        ("Upcoming", "Upcoming"),
        ("Due Today", "Due Today"),
        ("Overdue", "Overdue"),
        ("Contacted", "Contacted"),
        ("Completed", "Completed"),
    ]

    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="followups")
    visit = models.ForeignKey("consultation.Visit", on_delete=models.SET_NULL, null=True, blank=True, related_name="followups")
    doctor = models.ForeignKey("staff.Doctor", on_delete=models.PROTECT, related_name="followups")
    diagnosis_summary = models.CharField(max_length=255, blank=True)
    follow_up_date = models.DateField(db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Upcoming", db_index=True)
    contacted_at = models.DateTimeField(null=True, blank=True)
    contacted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="followups_contacted",
    )
    notes = models.TextField(blank=True)
    next_appointment = models.ForeignKey(
        "appointments.Appointment",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="source_followups",
    )

    class Meta:
        ordering = ["follow_up_date"]
        indexes = [
            models.Index(fields=["clinic", "follow_up_date", "status"]),
        ]

    @property
    def computed_status(self) -> str:
        if self.status in ("Completed", "Contacted"):
            return self.status
        today = timezone.localdate()
        if self.follow_up_date < today:
            return "Overdue"
        if self.follow_up_date == today:
            return "Due Today"
        return "Upcoming"

    def __str__(self):
        return f"Follow-up: {self.patient.full_name} on {self.follow_up_date}"
