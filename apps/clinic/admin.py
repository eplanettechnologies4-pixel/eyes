from django.contrib import admin

from .models import Branch, Clinic, ClinicSettings, NumberSequence

admin.site.register(Clinic)
admin.site.register(Branch)
admin.site.register(ClinicSettings)
admin.site.register(NumberSequence)
