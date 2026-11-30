from django.db.models import Q
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.audit import log_audit
from apps.core.exceptions import api_success
from apps.core.exports import csv_export_response
from apps.core.mixins import BaseClinicModelViewSet
from .filters import PatientFilter
from .models import Patient, PatientMedicalHistory
from .serializers import PatientBriefSerializer, PatientMedicalHistorySerializer, PatientSerializer
from .services import create_patient, find_duplicate_patients


class PatientViewSet(BaseClinicModelViewSet):
    queryset = Patient.objects.select_related("assigned_doctor", "assigned_doctor__user", "medical_history")
    serializer_class = PatientSerializer
    module_name = "patients"
    filterset_class = PatientFilter
    search_fields = ["patient_id", "full_name", "phone", "cnic", "city"]
    ordering_fields = ["registration_date", "full_name", "patient_id", "created_at"]
    permission_action_map = {
        "export": "export",
        "search": "view",
        "check_duplicate": "create",
        "medical_history": "edit",
    }

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        medical_data = data.pop("medical_history", None)
        patient = create_patient(self.get_clinic(), data, medical_data, user=request.user)
        out = self.get_serializer(patient)
        return Response({"success": True, "data": out.data, "message": "Patient registered."}, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        medical_data = serializer.validated_data.pop("medical_history", None)
        serializer.validated_data.pop("confirm_not_duplicate", None)
        patient = serializer.save(updated_by=self.request.user)
        if medical_data is not None:
            mh, _ = PatientMedicalHistory.objects.get_or_create(clinic=self.get_clinic(), patient=patient)
            for k, v in medical_data.items():
                setattr(mh, k, v)
            mh.updated_by = self.request.user
            mh.save()
        log_audit(action="update", model="Patient", object_id=str(patient.pk), user=self.request.user)

    @action(detail=False, methods=["get"])
    def search(self, request):
        q = (request.query_params.get("q") or "").strip()
        qs = self.get_queryset()
        if q:
            qs = qs.filter(Q(full_name__icontains=q) | Q(patient_id__icontains=q) | Q(phone__icontains=q) | Q(cnic__icontains=q))
        return api_success(PatientBriefSerializer(qs[:20], many=True).data)

    @action(detail=False, methods=["post"], url_path="check-duplicate")
    def check_duplicate(self, request):
        matches = find_duplicate_patients(
            self.get_clinic(),
            phone=request.data.get("phone", ""),
            cnic=request.data.get("cnic", ""),
            full_name=request.data.get("full_name", ""),
            date_of_birth=request.data.get("date_of_birth") or None,
            exclude_id=request.data.get("exclude_id") or None,
        )
        return api_success({"matches": PatientBriefSerializer(matches, many=True).data})

    @action(detail=True, methods=["get", "patch"], url_path="medical-history")
    def medical_history(self, request, pk=None):
        patient = self.get_object()
        mh, _ = PatientMedicalHistory.objects.get_or_create(clinic=self.get_clinic(), patient=patient)
        if request.method == "GET":
            return api_success(PatientMedicalHistorySerializer(mh).data)
        ser = PatientMedicalHistorySerializer(mh, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save(updated_by=request.user)
        log_audit(action="update", model="PatientMedicalHistory", object_id=str(mh.pk), user=request.user)
        return api_success(ser.data, message="Medical history updated.")

    @action(detail=True, methods=["get"])
    def visits(self, request, pk=None):
        from apps.consultation.serializers import VisitSerializer

        patient = self.get_object()
        qs = patient.visits.filter(is_deleted=False).select_related("doctor", "doctor__user").order_by("-visit_date")
        return api_success(VisitSerializer(qs, many=True).data)

    @action(detail=True, methods=["get"])
    def examinations(self, request, pk=None):
        from apps.examinations.serializers import EyeExaminationSerializer

        patient = self.get_object()
        qs = patient.examinations.filter(is_deleted=False).select_related("doctor", "doctor__user").order_by("-examined_at")
        return api_success(EyeExaminationSerializer(qs, many=True).data)

    @action(detail=True, methods=["get"], url_path="examinations/latest")
    def latest_examination(self, request, pk=None):
        from apps.examinations.serializers import EyeExaminationSerializer

        patient = self.get_object()
        exam = patient.examinations.filter(is_deleted=False).order_by("-examined_at").first()
        return api_success(EyeExaminationSerializer(exam).data if exam else None)

    @action(detail=True, methods=["get"])
    def prescriptions(self, request, pk=None):
        from apps.prescriptions.serializers import PrescriptionSerializer

        patient = self.get_object()
        qs = patient.prescriptions.filter(is_deleted=False).prefetch_related("items").order_by("-created_at")
        return api_success(PrescriptionSerializer(qs, many=True).data)

    @action(detail=True, methods=["get"])
    def invoices(self, request, pk=None):
        from apps.billing.serializers import InvoiceSerializer

        patient = self.get_object()
        qs = patient.invoices.filter(is_deleted=False).prefetch_related("items", "payments").order_by("-invoice_date")
        return api_success(InvoiceSerializer(qs, many=True).data)

    @action(detail=True, methods=["get"], url_path="optical-orders")
    def optical_orders(self, request, pk=None):
        from apps.optical.serializers import OpticalOrderSerializer

        patient = self.get_object()
        qs = patient.optical_orders.filter(is_deleted=False).prefetch_related("items").order_by("-order_date")
        return api_success(OpticalOrderSerializer(qs, many=True).data)

    @action(detail=True, methods=["get"])
    def ledger(self, request, pk=None):
        patient = self.get_object()
        invoices = patient.invoices.filter(is_deleted=False).order_by("invoice_date")
        entries = []
        for inv in invoices:
            entries.append(
                {
                    "date": inv.invoice_date.isoformat(),
                    "type": "Invoice",
                    "reference": inv.invoice_number,
                    "debit": str(inv.grand_total),
                    "credit": "0.00",
                    "status": inv.status,
                }
            )
            for pay in inv.payments.filter(is_deleted=False):
                entries.append(
                    {
                        "date": pay.paid_at.date().isoformat(),
                        "type": f"Payment ({pay.method})",
                        "reference": pay.receipt_number,
                        "debit": "0.00",
                        "credit": str(pay.amount),
                        "status": "Received",
                    }
                )
        return api_success({"outstanding_balance": str(patient.outstanding_balance), "entries": entries})

    @action(detail=False, methods=["get"])
    def export(self, request):
        qs = self.filter_queryset(self.get_queryset())
        headers = ["Patient ID", "Full Name", "Gender", "Age", "Phone", "City", "Registration Date", "Status", "Outstanding PKR"]
        rows = [
            [
                p.patient_id,
                p.full_name,
                p.gender,
                p.age or "",
                p.phone,
                p.city,
                p.registration_date.isoformat(),
                p.status,
                str(p.outstanding_balance),
            ]
            for p in qs[:2000]
        ]
        return csv_export_response("patients.csv", headers, rows, user=request.user, model_name="Patient")
