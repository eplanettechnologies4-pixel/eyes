from datetime import datetime
from django.utils import timezone
from rest_framework.decorators import action

from apps.core.exceptions import BusinessRuleError, api_success
from apps.core.mixins import BaseClinicModelViewSet
from .models import FollowUp
from .serializers import FollowUpSerializer
from .services import book_appointment_from_followup, sync_followup_statuses


class FollowUpViewSet(BaseClinicModelViewSet):
    queryset = FollowUp.objects.select_related("patient", "doctor", "doctor__user", "visit")
    serializer_class = FollowUpSerializer
    module_name = "followups"
    filterset_fields = ["status", "doctor", "patient", "follow_up_date"]
    search_fields = ["patient__full_name", "patient__patient_id", "patient__phone", "diagnosis_summary"]
    ordering_fields = ["follow_up_date", "status"]

    def get_queryset(self):
        clinic = self.get_clinic()
        if clinic:
            sync_followup_statuses(clinic)
        return super().get_queryset()

    @action(detail=True, methods=["post"])
    def contacted(self, request, pk=None):
        fu = self.get_object()
        fu.status = "Contacted"
        fu.contacted_at = timezone.now()
        fu.contacted_by = request.user
        if request.data.get("notes"):
            fu.notes = f"{fu.notes}\n{request.data['notes']}".strip()
        fu.updated_by = request.user
        fu.save()
        return api_success(FollowUpSerializer(fu).data, message="Marked as contacted.")

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        fu = self.get_object()
        fu.status = "Completed"
        fu.updated_by = request.user
        fu.save(update_fields=["status", "updated_by", "updated_at"])
        return api_success(FollowUpSerializer(fu).data, message="Follow-up completed.")

    @action(detail=True, methods=["post"], url_path="book-appointment")
    def book_appointment(self, request, pk=None):
        fu = self.get_object()
        date_str = request.data.get("date")
        time_str = request.data.get("start_time")
        if not date_str or not time_str:
            raise BusinessRuleError("Both date and start_time are required.")
        appt_date = datetime.strptime(date_str[:10], "%Y-%m-%d").date()
        appt = book_appointment_from_followup(
            fu,
            appt_date=appt_date,
            start_time_str=time_str,
            duration_minutes=int(request.data.get("duration_minutes") or 20),
            user=request.user,
        )
        return api_success({"appointment_id": str(appt.pk)}, message="Follow-up appointment booked.")
