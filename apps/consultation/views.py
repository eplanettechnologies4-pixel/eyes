from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from apps.core.pdf import pdf_response
from apps.core.permissions import ModulePermissionMixin
from apps.examinations.models import DiagnosisCatalog
from apps.patients.models import Patient, PatientMedicalHistory
from apps.staff.models import Doctor
from .models import Visit
from .services import create_visit


class ConsultationListView(ModulePermissionMixin, View):
    module_name = "consultation"

    def get(self, request):
        clinic = request.user.clinic
        doctors = Doctor.objects.for_clinic(clinic).select_related("user")
        patients = Patient.objects.for_clinic(clinic).order_by("-created_at")[:50]
        return render(
            request,
            "consultation/list.html",
            {
                "page_breadcrumb": "Consultations",
                "doctors": doctors,
                "patients": patients,
            },
        )


class ConsultationStartView(ModulePermissionMixin, View):
    module_name = "consultation"
    required_action = "create"

    def get(self, request):
        clinic = request.user.clinic
        patient_id = request.GET.get("patient")
        doctor_id = request.GET.get("doctor")
        patient = get_object_or_404(Patient.objects.for_clinic(clinic), pk=patient_id)
        doctor = (
            Doctor.objects.for_clinic(clinic).filter(pk=doctor_id).first()
            or getattr(request.user, "doctor_profile", None)
            or patient.assigned_doctor
            or Doctor.objects.for_clinic(clinic).first()
        )
        visit = create_visit(clinic, patient=patient, doctor=doctor, user=request.user)
        return redirect("consultation:consultation_workspace", pk=visit.pk)


class ConsultationWorkspaceView(ModulePermissionMixin, View):
    module_name = "consultation"

    def get(self, request, pk):
        clinic = request.user.clinic
        visit = get_object_or_404(
            Visit.objects.for_clinic(clinic).select_related("patient", "doctor", "doctor__user"),
            pk=pk,
        )
        patient = visit.patient
        mh, _ = PatientMedicalHistory.objects.get_or_create(clinic=clinic, patient=patient)
        prev_visits = patient.visits.filter(is_deleted=False).exclude(pk=visit.pk).order_by("-visit_date")[:5]
        prev_exams = patient.examinations.filter(is_deleted=False).order_by("-examined_at")[:3]
        prev_rx = patient.prescriptions.filter(is_deleted=False).order_by("-created_at")[:3]
        diagnoses_catalog = DiagnosisCatalog.objects.for_clinic(clinic).filter(is_active=True).order_by("name")
        visit_diagnoses = visit.diagnoses.filter(is_deleted=False).select_related("diagnosis")
        current_exam = visit.examinations.filter(is_deleted=False).first()
        current_rx = visit.prescriptions.filter(is_deleted=False).first()

        return render(
            request,
            "consultation/workspace.html",
            {
                "page_breadcrumb": f"Visit {visit.visit_number}",
                "visit": visit,
                "patient": patient,
                "medical_history": mh,
                "prev_visits": prev_visits,
                "prev_exams": prev_exams,
                "prev_rx": prev_rx,
                "diagnoses_catalog": diagnoses_catalog,
                "visit_diagnoses": visit_diagnoses,
                "current_exam": current_exam,
                "current_rx": current_rx,
            },
        )


class ConsultationPrintView(ModulePermissionMixin, View):
    module_name = "consultation"
    required_action = "print"

    def get(self, request, pk):
        clinic = request.user.clinic
        visit = get_object_or_404(
            Visit.objects.for_clinic(clinic).select_related("patient", "doctor", "doctor__user"),
            pk=pk,
        )
        ctx = {
            "visit": visit,
            "clinic": clinic,
            "diagnoses": visit.diagnoses.filter(is_deleted=False).select_related("diagnosis"),
            "exam": visit.examinations.filter(is_deleted=False).first(),
            "prescription": visit.prescriptions.filter(is_deleted=False).prefetch_related("items").first(),
        }
        if request.GET.get("pdf") == "1":
            return pdf_response(
                "consultation/print_summary.html",
                ctx,
                f"consultation-{visit.visit_number}.pdf",
                user=request.user,
                model_name="Visit",
                object_id=str(visit.pk),
            )
        return render(request, "consultation/print_summary.html", ctx)
