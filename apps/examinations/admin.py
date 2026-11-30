from django.contrib import admin

from .models import DiagnosisCatalog, EyeExamination, VisitDiagnosis

admin.site.register(DiagnosisCatalog)
admin.site.register(VisitDiagnosis)
admin.site.register(EyeExamination)
