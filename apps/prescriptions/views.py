from django.shortcuts import get_object_or_404, render
from django.views import View

from apps.consultation.models import Visit
from apps.core.pdf import pdf_response
from apps.core.permissions import ModulePermissionMixin
from apps.patients.models import Patient
from apps.staff.models import Doctor
from .models import MedicineCatalog, Prescription


class PrescriptionListView(ModulePermissionMixin, View):
    module_name = "prescriptions"

    def get(self, request):
        clinic = request.user.clinic
        doctors = Doctor.objects.for_clinic(clinic).select_related("user")
        return render(request, "prescriptions/list.html", {"page_breadcrumb": "Prescriptions", "doctors": doctors})


class PrescriptionFormView(ModulePermissionMixin, View):
    module_name = "prescriptions"
    required_action = "create"

    def get(self, request, pk=None):
        clinic = request.user.clinic
        rx = get_object_or_404(Prescription.objects.for_clinic(clinic).prefetch_related("items"), pk=pk) if pk else None
        visit_id = request.GET.get("visit") or (rx.visit_id if rx else None)
        patient_id = request.GET.get("patient") or (rx.patient_id if rx else None)
        visit = Visit.objects.for_clinic(clinic).filter(pk=visit_id).first() if visit_id else None
        patient = visit.patient if visit else (Patient.objects.for_clinic(clinic).filter(pk=patient_id).first() if patient_id else None)
        doctors = Doctor.objects.for_clinic(clinic).select_related("user")
        medicines = MedicineCatalog.objects.for_clinic(clinic).filter(is_active=True).order_by("name")
        latest_exam = patient.examinations.filter(is_deleted=False).order_by("-examined_at").first() if patient else None

        return render(
            request,
            "prescriptions/form.html",
            {
                "page_breadcrumb": "Create Prescription" if not rx else f"Edit {rx.prescription_number}",
                "rx": rx,
                "visit": visit,
                "patient": patient,
                "doctors": doctors,
                "medicines": medicines,
                "latest_exam": latest_exam,
            },
        )


class PrescriptionDetailView(ModulePermissionMixin, View):
    module_name = "prescriptions"

    def get(self, request, pk):
        clinic = request.user.clinic
        rx = get_object_or_404(
            Prescription.objects.for_clinic(clinic).select_related("patient", "doctor", "doctor__user").prefetch_related("items"),
            pk=pk,
        )
        return render(
            request,
            "prescriptions/detail.html",
            {"page_breadcrumb": rx.prescription_number, "rx": rx},
        )


class PrescriptionPrintView(ModulePermissionMixin, View):
    module_name = "prescriptions"
    required_action = "print"

    def get(self, request, pk):
        clinic = request.user.clinic
        rx = get_object_or_404(
            Prescription.objects.for_clinic(clinic).select_related("patient", "doctor", "doctor__user").prefetch_related("items"),
            pk=pk,
        )
        ctx = {"rx": rx, "clinic": clinic, "settings": clinic.settings}
        if request.GET.get("pdf") == "1":
            return pdf_response(
                "prescriptions/print_prescription.html",
                ctx,
                f"rx-{rx.prescription_number}.pdf",
                user=request.user,
                model_name="Prescription",
                object_id=str(rx.pk),
            )
        return render(request, "prescriptions/print_prescription.html", ctx)
