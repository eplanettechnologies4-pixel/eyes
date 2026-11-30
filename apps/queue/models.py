from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class QueueToken(BaseModel):
    STATUS_CHOICES = [
        ("Waiting", "Waiting"),
        ("Called", "Called"),
        ("In Consultation", "In Consultation"),
        ("Skipped", "Skipped"),
        ("Completed", "Completed"),
        ("Cancelled", "Cancelled"),
    ]
    PRIORITY_CHOICES = [
        ("Normal", "Normal"),
        ("Urgent", "Urgent"),
        ("Emergency", "Emergency"),
    ]

    date = models.DateField(default=timezone.localdate, db_index=True)
    token_number = models.PositiveIntegerField()
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="queue_tokens")
    appointment = models.OneToOneField(
        "appointments.Appointment",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="queue_token",
    )
    doctor = models.ForeignKey("staff.Doctor", on_delete=models.PROTECT, related_name="queue_tokens")
    visit_type = models.CharField(max_length=60, default="General Eye Checkup")
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default="Normal", db_index=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default="Waiting", db_index=True)
    check_in_time = models.DateTimeField(default=timezone.now)
    called_time = models.DateTimeField(null=True, blank=True)
    start_time = models.DateTimeField(null=True, blank=True)
    end_time = models.DateTimeField(null=True, blank=True)
    transferred_from = models.ForeignKey(
        "staff.Doctor",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transferred_tokens",
    )

    class Meta:
        ordering = ["date", "token_number"]
        indexes = [
            models.Index(fields=["clinic", "date", "status"]),
            models.Index(fields=["clinic", "date", "doctor"]),
        ]

    def __str__(self):
        return f"Token #{self.token_number} ({self.patient.full_name})"

    @property
    def waiting_minutes(self) -> int:
        ref = self.start_time or timezone.now()
        delta = ref - self.check_in_time
        return max(0, int(delta.total_seconds() // 60))
