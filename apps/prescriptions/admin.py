from django.contrib import admin

from .models import MedicineCatalog, Prescription, PrescriptionItem

admin.site.register(MedicineCatalog)
admin.site.register(Prescription)
admin.site.register(PrescriptionItem)
