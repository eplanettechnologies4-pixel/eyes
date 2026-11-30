from django.shortcuts import get_object_or_404, render
from django.views import View

from apps.core.pdf import pdf_response
from apps.core.permissions import ModulePermissionMixin
from apps.staff.models import Doctor
from .models import Patient, PatientMedicalHistory


class PatientListView(ModulePermissionMixin, View):
    module_name = "patients"

    def get(self, request):
        clinic = request.user.clinic
        doctors = Doctor.objects.for_clinic(clinic).select_related("user")
        return render(
            request,
            "patients/list.html",
            {"page_breadcrumb": "Patients", "doctors": doctors},
        )


class PatientCreateView(ModulePermissionMixin, View):
    module_name = "patients"
    required_action = "create"

    def get(self, request):
        clinic = request.user.clinic
        doctors = Doctor.objects.for_clinic(clinic).select_related("user")
        return render(
            request,
            "patients/form.html",
            {"page_breadcrumb": "Register Patient", "doctors": doctors, "patient": None},
        )


class PatientEditView(ModulePermissionMixin, View):
    module_name = "patients"
    required_action = "edit"

    def get(self, request, pk):
        clinic = request.user.clinic
        patient = get_object_or_404(Patient.objects.for_clinic(clinic).select_related("medical_history"), pk=pk)
        doctors = Doctor.objects.for_clinic(clinic).select_related("user")
        return render(
            request,
            "patients/form.html",
            {"page_breadcrumb": f"Edit {patient.patient_id}", "doctors": doctors, "patient": patient},
        )


class PatientDetailView(ModulePermissionMixin, View):
    module_name = "patients"

    def get(self, request, pk):
        clinic = request.user.clinic
        patient = get_object_or_404(
            Patient.objects.for_clinic(clinic).select_related("assigned_doctor", "assigned_doctor__user"),
            pk=pk,
        )
        mh, _ = PatientMedicalHistory.objects.get_or_create(clinic=clinic, patient=patient)
        visits = patient.visits.filter(is_deleted=False).select_related("doctor", "doctor__user").order_by("-visit_date")
        examinations = patient.examinations.filter(is_deleted=False).select_related("doctor", "doctor__user").order_by("-examined_at")
        prescriptions = patient.prescriptions.filter(is_deleted=False).select_related("doctor", "doctor__user").prefetch_related("items").order_by("-created_at")
        invoices = patient.invoices.filter(is_deleted=False).prefetch_related("payments").order_by("-invoice_date")
        optical_orders = patient.optical_orders.filter(is_deleted=False).order_by("-order_date")
        followups = patient.followups.filter(is_deleted=False).order_by("follow_up_date")
        return render(
            request,
            "patients/detail.html",
            {
                "page_breadcrumb": patient.full_name,
                "patient": patient,
                "medical_history": mh,
                "visits": visits,
                "examinations": examinations,
                "prescriptions": prescriptions,
                "invoices": invoices,
                "optical_orders": optical_orders,
                "followups": followups,
                "next_followup": followups.exclude(status="Completed").first(),
            },
        )


class PatientPrintCardView(ModulePermissionMixin, View):
    module_name = "patients"
    required_action = "print"

    def get(self, request, pk):
        clinic = request.user.clinic
        patient = get_object_or_404(Patient.objects.for_clinic(clinic), pk=pk)
        ctx = {"patient": patient, "clinic": clinic, "settings": clinic.settings}
        if request.GET.get("pdf") == "1":
            return pdf_response(
                "patients/print_card.html",
                ctx,
                f"patient-{patient.patient_id}.pdf",
                user=request.user,
                model_name="Patient",
                object_id=str(patient.pk),
            )
        return render(request, "patients/print_card.html", ctx)


class MedicalHistoryDirectoryView(ModulePermissionMixin, View):
    module_name = "patients"

    def get(self, request):
        clinic = request.user.clinic
        histories = (
            PatientMedicalHistory.objects.for_clinic(clinic)
            .select_related("patient")
            .order_by("-updated_at")[:100]
        )
        return render(
            request,
            "patients/medical_history_directory.html",
            {"page_breadcrumb": "Medical History", "histories": histories},
        )
