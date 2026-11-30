from decimal import Decimal
from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class Doctor(BaseModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="doctor_profile",
    )
    staff_id = models.CharField(max_length=30, db_index=True)
    qualifications = models.CharField(max_length=255, default="MBBS, FCPS (Ophthalmology)")
    specialization = models.CharField(max_length=200, default="Consultant Ophthalmologist")
    consultation_fee = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("1500.00"))
    bio = models.TextField(blank=True)
    is_available = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["user__first_name", "user__username"]
        constraints = [
            models.UniqueConstraint(fields=["clinic", "staff_id"], name="uniq_doctor_staff_id"),
        ]

    def __str__(self):
        return f"Dr. {self.user.display_name}"

    @property
    def full_name(self):
        name = self.user.display_name
        return name if name.startswith("Dr.") else f"Dr. {name}"


class DoctorSchedule(BaseModel):
    WEEKDAYS = [
        (0, "Monday"),
        (1, "Tuesday"),
        (2, "Wednesday"),
        (3, "Thursday"),
        (4, "Friday"),
        (5, "Saturday"),
        (6, "Sunday"),
    ]

    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name="schedules")
    weekday = models.PositiveSmallIntegerField(choices=WEEKDAYS)
    start_time = models.TimeField()
    end_time = models.TimeField()
    slot_minutes = models.PositiveIntegerField(default=20)
    is_working = models.BooleanField(default=True)

    class Meta:
        ordering = ["doctor", "weekday", "start_time"]
        constraints = [
            models.UniqueConstraint(fields=["doctor", "weekday"], name="uniq_doctor_weekday"),
        ]

    def __str__(self):
        return f"{self.doctor.full_name} - {self.get_weekday_display()}"


class StaffProfile(BaseModel):
    STATUS_CHOICES = [("Active", "Active"), ("Inactive", "Inactive")]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="staff_profile",
    )
    staff_id = models.CharField(max_length=30, db_index=True)
    department = models.CharField(max_length=120, default="Administration")
    joining_date = models.DateField(null=True, blank=True)
    photo = models.ImageField(upload_to="staff/photos/", null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Active")

    class Meta:
        ordering = ["user__first_name", "user__username"]

    def __str__(self):
        return f"{self.user.display_name} ({self.department})"
