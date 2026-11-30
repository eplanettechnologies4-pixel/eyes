from django.contrib import admin

from .models import Patient, PatientMedicalHistory

admin.site.register(Patient)
admin.site.register(PatientMedicalHistory)
