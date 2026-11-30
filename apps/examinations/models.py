from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class DiagnosisCatalog(BaseModel):
    code = models.CharField(max_length=20, blank=True)
    name = models.CharField(max_length=150, db_index=True)
    category = models.CharField(max_length=80, default="General Ophthalmology")
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["clinic", "name"], name="uniq_diagnosis_name_per_clinic"),
        ]

    def __str__(self):
        return f"{self.name} ({self.code})" if self.code else self.name


class VisitDiagnosis(BaseModel):
    visit = models.ForeignKey("consultation.Visit", on_delete=models.CASCADE, related_name="diagnoses")
    diagnosis = models.ForeignKey(DiagnosisCatalog, on_delete=models.PROTECT, related_name="visit_diagnoses")
    is_primary = models.BooleanField(default=False)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-is_primary", "diagnosis__name"]

    def __str__(self):
        return f"{self.visit.visit_number} - {self.diagnosis.name}"


class EyeExamination(BaseModel):
    IOP_METHOD_CHOICES = [
        ("Goldmann", "Goldmann Applanation"),
        ("Non-contact", "Non-Contact (Air Puff)"),
        ("iCare", "iCare Rebound"),
    ]

    visit = models.ForeignKey("consultation.Visit", on_delete=models.PROTECT, related_name="examinations")
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="examinations")
    doctor = models.ForeignKey("staff.Doctor", on_delete=models.PROTECT, related_name="examinations")
    examined_at = models.DateTimeField(default=timezone.now, db_index=True)

    # Visual Acuity (OD / OS)
    od_ucva_distance = models.CharField(max_length=20, blank=True)
    os_ucva_distance = models.CharField(max_length=20, blank=True)
    od_cva_distance = models.CharField(max_length=20, blank=True)
    os_cva_distance = models.CharField(max_length=20, blank=True)
    od_near_vision = models.CharField(max_length=20, blank=True)
    os_near_vision = models.CharField(max_length=20, blank=True)
    od_pinhole = models.CharField(max_length=20, blank=True)
    os_pinhole = models.CharField(max_length=20, blank=True)
    od_bcva = models.CharField(max_length=20, blank=True)
    os_bcva = models.CharField(max_length=20, blank=True)

    # Auto-Refraction
    od_ar_sph = models.CharField(max_length=16, blank=True)
    od_ar_cyl = models.CharField(max_length=16, blank=True)
    od_ar_axis = models.CharField(max_length=16, blank=True)
    os_ar_sph = models.CharField(max_length=16, blank=True)
    os_ar_cyl = models.CharField(max_length=16, blank=True)
    os_ar_axis = models.CharField(max_length=16, blank=True)

    # Subjective Refraction
    od_sr_sph = models.CharField(max_length=16, blank=True)
    od_sr_cyl = models.CharField(max_length=16, blank=True)
    od_sr_axis = models.CharField(max_length=16, blank=True)
    os_sr_sph = models.CharField(max_length=16, blank=True)
    os_sr_cyl = models.CharField(max_length=16, blank=True)
    os_sr_axis = models.CharField(max_length=16, blank=True)

    # Final Prescription Refraction
    od_final_sph = models.CharField(max_length=16, blank=True)
    od_final_cyl = models.CharField(max_length=16, blank=True)
    od_final_axis = models.CharField(max_length=16, blank=True)
    od_final_add = models.CharField(max_length=16, blank=True)
    os_final_sph = models.CharField(max_length=16, blank=True)
    os_final_cyl = models.CharField(max_length=16, blank=True)
    os_final_axis = models.CharField(max_length=16, blank=True)
    os_final_add = models.CharField(max_length=16, blank=True)
    od_pd = models.CharField(max_length=16, blank=True)
    os_pd = models.CharField(max_length=16, blank=True)
    pd_distance = models.CharField(max_length=16, blank=True)
    pd_near = models.CharField(max_length=16, blank=True)

    # Eye Pressure (IOP)
    od_iop = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    os_iop = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    iop_method = models.CharField(max_length=30, choices=IOP_METHOD_CHOICES, default="Goldmann")
    iop_time = models.TimeField(null=True, blank=True)

    # Clinical Findings (per eye)
    od_external = models.TextField(blank=True)
    os_external = models.TextField(blank=True)
    od_pupil = models.TextField(blank=True)
    os_pupil = models.TextField(blank=True)
    od_cornea = models.TextField(blank=True)
    os_cornea = models.TextField(blank=True)
    od_slit_lamp = models.TextField(blank=True)
    os_slit_lamp = models.TextField(blank=True)
    od_lens = models.TextField(blank=True)
    os_lens = models.TextField(blank=True)
    od_fundus = models.TextField(blank=True)
    os_fundus = models.TextField(blank=True)
    od_retina = models.TextField(blank=True)
    os_retina = models.TextField(blank=True)
    od_optic_nerve = models.TextField(blank=True)
    os_optic_nerve = models.TextField(blank=True)
    od_other_findings = models.TextField(blank=True)
    os_other_findings = models.TextField(blank=True)

    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-examined_at"]

    def __str__(self):
        return f"Exam {self.examined_at:%Y-%m-%d} - {self.patient.full_name}"
