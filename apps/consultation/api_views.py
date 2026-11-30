from datetime import datetime
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.exceptions import BusinessRuleError, api_success
from apps.core.mixins import BaseClinicModelViewSet
from apps.examinations.models import DiagnosisCatalog, VisitDiagnosis
from apps.examinations.serializers import VisitDiagnosisSerializer
from .models import Visit
from .serializers import VisitSerializer
from .services import complete_visit, create_visit


class VisitViewSet(BaseClinicModelViewSet):
    queryset = Visit.objects.select_related("patient", "doctor", "doctor__user").prefetch_related("diagnoses__diagnosis")
    serializer_class = VisitSerializer
    module_name = "consultation"
    filterset_fields = ["status", "doctor", "patient", "visit_date"]
    search_fields = ["visit_number", "patient__full_name", "patient__patient_id", "chief_complaint"]
    ordering_fields = ["visit_date", "created_at", "status"]

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = dict(ser.validated_data)
        patient = data.pop("patient")
        doctor = data.pop("doctor")
        visit = create_visit(self.get_clinic(), patient=patient, doctor=doctor, user=request.user, **data)
        return Response({"success": True, "data": self.get_serializer(visit).data, "message": "Visit created."}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        visit = self.get_object()
        fu_raw = request.data.get("follow_up_date")
        fu_date = datetime.strptime(fu_raw[:10], "%Y-%m-%d").date() if fu_raw else None
        result = complete_visit(
            visit,
            follow_up_date=fu_date,
            create_invoice=request.data.get("create_invoice", True),
            user=request.user,
        )
        return api_success(
            {
                "visit": VisitSerializer(result["visit"]).data,
                "invoice_id": result["invoice_id"],
                "followup_id": result["followup_id"],
            },
            message="Visit completed.",
        )

    @action(detail=True, methods=["post"])
    def diagnoses(self, request, pk=None):
        visit = self.get_object()
        items = request.data.get("diagnoses", [])
        if not isinstance(items, list):
            raise BusinessRuleError("Expected a list under 'diagnoses'.")

        VisitDiagnosis.objects.filter(visit=visit).delete()
        created = []
        for item in items:
            diag = DiagnosisCatalog.objects.filter(pk=item.get("diagnosis")).first()
            if not diag:
                continue
            vd = VisitDiagnosis.objects.create(
                clinic=self.get_clinic(),
                visit=visit,
                diagnosis=diag,
                is_primary=bool(item.get("is_primary", False)),
                notes=item.get("notes", ""),
                created_by=request.user,
                updated_by=request.user,
            )
            created.append(vd)
        return api_success(VisitDiagnosisSerializer(created, many=True).data, message="Diagnoses updated.")
