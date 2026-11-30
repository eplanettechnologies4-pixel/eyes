from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.exceptions import BusinessRuleError, api_success
from apps.core.mixins import BaseClinicModelViewSet
from apps.patients.models import Patient
from apps.staff.models import Doctor
from .models import QueueToken
from .serializers import QueueTokenSerializer
from .services import call_next_token, create_queue_token, start_consultation_for_token


class QueueTokenViewSet(BaseClinicModelViewSet):
    queryset = QueueToken.objects.select_related("patient", "doctor", "doctor__user", "appointment", "visit")
    serializer_class = QueueTokenSerializer
    module_name = "queue"
    filterset_fields = ["date", "doctor", "status", "priority"]
    search_fields = ["patient__full_name", "patient__patient_id", "token_number"]
    ordering_fields = ["token_number", "check_in_time", "priority"]

    def get_queryset(self):
        qs = super().get_queryset()
        if "date" not in self.request.query_params and self.action == "list":
            qs = qs.filter(date=timezone.localdate())
        return qs

    @action(detail=False, methods=["post"], url_path="walk-in")
    def walk_in(self, request):
        patient_id = request.data.get("patient")
        doctor_id = request.data.get("doctor")
        if not patient_id or not doctor_id:
            raise BusinessRuleError("Both patient and doctor are required.")
        patient = Patient.objects.for_clinic(self.get_clinic()).filter(pk=patient_id).first()
        doctor = Doctor.objects.for_clinic(self.get_clinic()).filter(pk=doctor_id).first()
        if not patient or not doctor:
            raise BusinessRuleError("Invalid patient or doctor.")
        token = create_queue_token(
            clinic=self.get_clinic(),
            patient=patient,
            doctor=doctor,
            visit_type=request.data.get("visit_type") or "Walk-in Consultation",
            priority=request.data.get("priority") or "Normal",
            user=request.user,
        )
        return Response(
            {"success": True, "data": QueueTokenSerializer(token).data, "message": f"Walk-in Token #{token.token_number} issued."},
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=["post"], url_path="call-next")
    def call_next(self, request):
        doctor_id = request.data.get("doctor")
        doctor = Doctor.objects.for_clinic(self.get_clinic()).filter(pk=doctor_id).first() if doctor_id else None
        token = call_next_token(self.get_clinic(), doctor=doctor, user=request.user)
        return api_success(QueueTokenSerializer(token).data, message=f"Calling Token #{token.token_number}.")

    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        token = self.get_object()
        token, visit = start_consultation_for_token(token, user=request.user)
        return api_success(
            {"token": QueueTokenSerializer(token).data, "visit_id": str(visit.pk)},
            message="Consultation started.",
        )

    @action(detail=True, methods=["post"])
    def skip(self, request, pk=None):
        token = self.get_object()
        token.status = "Skipped"
        token.updated_by = request.user
        token.save(update_fields=["status", "updated_by", "updated_at"])
        return api_success(QueueTokenSerializer(token).data, message="Token skipped.")

    @action(detail=True, methods=["post"])
    def priority(self, request, pk=None):
        token = self.get_object()
        prio = request.data.get("priority") or "Urgent"
        token.priority = prio
        token.updated_by = request.user
        token.save(update_fields=["priority", "updated_by", "updated_at"])
        return api_success(QueueTokenSerializer(token).data, message=f"Priority set to {prio}.")

    @action(detail=True, methods=["post"])
    def transfer(self, request, pk=None):
        token = self.get_object()
        new_doc_id = request.data.get("doctor")
        new_doc = Doctor.objects.for_clinic(self.get_clinic()).filter(pk=new_doc_id).first()
        if not new_doc:
            raise BusinessRuleError("Target doctor not found.")
        token.transferred_from = token.doctor
        token.doctor = new_doc
        token.status = "Waiting"
        token.updated_by = request.user
        token.save(update_fields=["transferred_from", "doctor", "status", "updated_by", "updated_at"])
        return api_success(QueueTokenSerializer(token).data, message=f"Transferred to {new_doc.full_name}.")

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        token = self.get_object()
        token.status = "Completed"
        token.end_time = timezone.now()
        token.updated_by = request.user
        token.save(update_fields=["status", "end_time", "updated_by", "updated_at"])
        if token.appointment:
            token.appointment.status = "Completed"
            token.appointment.save(update_fields=["status", "updated_at"])
        return api_success(QueueTokenSerializer(token).data, message="Token completed.")
