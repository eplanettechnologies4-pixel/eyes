from django.shortcuts import get_object_or_404, render
from django.views import View

from apps.consultation.models import Visit
from apps.core.pdf import pdf_response
from apps.core.permissions import ModulePermissionMixin
from apps.patients.models import Patient
from apps.staff.models import Doctor
from .models import EyeExamination


class ExaminationListView(ModulePermissionMixin, View):
    module_name = "examinations"

    def get(self, request):
        clinic = request.user.clinic
        doctors = Doctor.objects.for_clinic(clinic).select_related("user")
        return render(request, "examinations/list.html", {"page_breadcrumb": "Eye Examinations", "doctors": doctors})


class ExaminationFormView(ModulePermissionMixin, View):
    module_name = "examinations"
    required_action = "create"

    def get(self, request, pk=None):
        clinic = request.user.clinic
        exam = get_object_or_404(EyeExamination.objects.for_clinic(clinic), pk=pk) if pk else None
        visit_id = request.GET.get("visit") or (exam.visit_id if exam else None)
        patient_id = request.GET.get("patient") or (exam.patient_id if exam else None)
        visit = Visit.objects.for_clinic(clinic).filter(pk=visit_id).first() if visit_id else None
        patient = visit.patient if visit else (Patient.objects.for_clinic(clinic).filter(pk=patient_id).first() if patient_id else None)
        doctors = Doctor.objects.for_clinic(clinic).select_related("user")
        prev_exam = (
            EyeExamination.objects.for_clinic(clinic)
            .filter(patient=patient)
            .exclude(pk=exam.pk if exam else None)
            .order_by("-examined_at")
            .first()
            if patient
            else None
        )
        return render(
            request,
            "examinations/form.html",
            {
                "page_breadcrumb": "Eye Examination",
                "exam": exam,
                "visit": visit,
                "patient": patient,
                "doctors": doctors,
                "prev_exam": prev_exam,
                "iop_methods": EyeExamination.IOP_METHOD_CHOICES,
            },
        )


class ExaminationDetailView(ModulePermissionMixin, View):
    module_name = "examinations"

    def get(self, request, pk):
        clinic = request.user.clinic
        exam = get_object_or_404(
            EyeExamination.objects.for_clinic(clinic).select_related("patient", "doctor", "doctor__user", "visit"),
            pk=pk,
        )
        other_exams = (
            EyeExamination.objects.for_clinic(clinic)
            .filter(patient=exam.patient)
            .exclude(pk=exam.pk)
            .order_by("-examined_at")
        )
        return render(
            request,
            "examinations/detail.html",
            {"page_breadcrumb": f"Exam {exam.patient.full_name}", "exam": exam, "other_exams": other_exams},
        )


class ExaminationPrintView(ModulePermissionMixin, View):
    module_name = "examinations"
    required_action = "print"

    def get(self, request, pk):
        clinic = request.user.clinic
        exam = get_object_or_404(
            EyeExamination.objects.for_clinic(clinic).select_related("patient", "doctor", "doctor__user", "visit"),
            pk=pk,
        )
        ctx = {"exam": exam, "clinic": clinic}
        if request.GET.get("pdf") == "1":
            return pdf_response(
                "examinations/print_report.html",
                ctx,
                f"exam-{exam.patient.patient_id}.pdf",
                user=request.user,
                model_name="EyeExamination",
                object_id=str(exam.pk),
            )
        return render(request, "examinations/print_report.html", ctx)
