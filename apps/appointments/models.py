from datetime import datetime, timedelta
from django.db import models

from apps.core.models import BaseModel


class Appointment(BaseModel):
    TYPE_CHOICES = [
        ("General Eye Checkup", "General Eye Checkup"),
        ("Vision Test", "Vision Test"),
        ("Follow-up", "Follow-up"),
        ("Contact Lens Consultation", "Contact Lens Consultation"),
        ("Eye Pressure Check", "Eye Pressure Check"),
        ("Surgery Consultation", "Surgery Consultation"),
        ("Emergency", "Emergency"),
    ]
    PRIORITY_CHOICES = [
        ("Normal", "Normal"),
        ("Urgent", "Urgent"),
        ("Emergency", "Emergency"),
    ]
    STATUS_CHOICES = [
        ("Scheduled", "Scheduled"),
        ("Confirmed", "Confirmed"),
        ("Checked In", "Checked In"),
        ("Waiting", "Waiting"),
        ("In Consultation", "In Consultation"),
        ("Completed", "Completed"),
        ("Cancelled", "Cancelled"),
        ("No Show", "No Show"),
    ]
    SOURCE_CHOICES = [
        ("walk-in", "Walk-in"),
        ("phone", "Phone"),
        ("online", "Online"),
        ("follow-up", "Follow-up"),
    ]

    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="appointments")
    doctor = models.ForeignKey("staff.Doctor", on_delete=models.PROTECT, related_name="appointments")
    date = models.DateField(db_index=True)
    start_time = models.TimeField(db_index=True)
    duration_minutes = models.PositiveIntegerField(default=20)
    end_time = models.TimeField()
    appointment_type = models.CharField(max_length=50, choices=TYPE_CHOICES, default="General Eye Checkup")
    reason = models.CharField(max_length=255, blank=True)
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default="Normal")
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default="Scheduled", db_index=True)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default="phone")
    rescheduled_from = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True, related_name="reschedules")
    cancelled_reason = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["date", "start_time"]
        indexes = [
            models.Index(fields=["clinic", "date", "doctor"]),
            models.Index(fields=["clinic", "status", "date"]),
        ]

    def save(self, *args, **kwargs):
        if self.start_time and self.duration_minutes:
            dt = datetime.combine(self.date, self.start_time) + timedelta(minutes=int(self.duration_minutes))
            self.end_time = dt.time()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.date} {self.start_time:%H:%M} - {self.patient.full_name} ({self.doctor.full_name})"
