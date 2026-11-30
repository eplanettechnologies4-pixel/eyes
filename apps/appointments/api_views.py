from datetime import date, datetime
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.audit import log_audit
from apps.core.exceptions import BusinessRuleError, api_success
from apps.core.mixins import BaseClinicModelViewSet
from apps.staff.models import Doctor
from .filters import AppointmentFilter
from .models import Appointment
from .serializers import AppointmentSerializer
from .services import check_in_appointment, create_appointment, get_free_slots, reschedule_appointment

STATUS_COLORS = {
    "Scheduled": "#3B82F6",
    "Confirmed": "#16845B",
    "Checked In": "#0D9488",
    "Waiting": "#F59E0B",
    "In Consultation": "#6366F1",
    "Completed": "#16A34A",
    "Cancelled": "#94A3B8",
    "No Show": "#DC5252",
}


class AppointmentViewSet(BaseClinicModelViewSet):
    queryset = Appointment.objects.select_related("patient", "doctor", "doctor__user")
    serializer_class = AppointmentSerializer
    module_name = "appointments"
    filterset_class = AppointmentFilter
    search_fields = ["patient__full_name", "patient__patient_id", "patient__phone", "doctor__user__first_name"]
    ordering_fields = ["date", "start_time", "status"]

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        appt = create_appointment(self.get_clinic(), dict(ser.validated_data), user=request.user)
        return Response({"success": True, "data": self.get_serializer(appt).data, "message": "Appointment booked."}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="check-in")
    def check_in(self, request, pk=None):
        from apps.queue.serializers import QueueTokenSerializer

        appt = self.get_object()
        token = check_in_appointment(appt, user=request.user)
        return api_success(
            {"appointment": AppointmentSerializer(appt).data, "token": QueueTokenSerializer(token).data},
            message=f"Checked in as Token #{token.token_number}.",
        )

    @action(detail=True, methods=["post"])
    def reschedule(self, request, pk=None):
        appt = self.get_object()
        new_date_raw = request.data.get("date")
        new_time_raw = request.data.get("start_time")
        if not new_date_raw or not new_time_raw:
            raise BusinessRuleError("Both date and start_time are required.")
        new_date = datetime.strptime(new_date_raw[:10], "%Y-%m-%d").date()
        new_time = datetime.strptime(new_time_raw[:5], "%H:%M").time()
        appt = reschedule_appointment(
            appt,
            new_date=new_date,
            new_start_time=new_time,
            new_duration=request.data.get("duration_minutes"),
            user=request.user,
        )
        return api_success(AppointmentSerializer(appt).data, message="Appointment rescheduled.")

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        appt = self.get_object()
        appt.status = "Cancelled"
        appt.cancelled_reason = request.data.get("reason", "")
        appt.updated_by = request.user
        appt.save(update_fields=["status", "cancelled_reason", "updated_by", "updated_at"])
        log_audit(action="cancel", model="Appointment", object_id=str(appt.pk), user=request.user)
        return api_success(AppointmentSerializer(appt).data, message="Appointment cancelled.")

    @action(detail=True, methods=["post"], url_path="no-show")
    def no_show(self, request, pk=None):
        appt = self.get_object()
        appt.status = "No Show"
        appt.updated_by = request.user
        appt.save(update_fields=["status", "updated_by", "updated_at"])
        log_audit(action="no_show", model="Appointment", object_id=str(appt.pk), user=request.user)
        return api_success(AppointmentSerializer(appt).data, message="Marked as No Show.")

    @action(detail=False, methods=["get"])
    def availability(self, request):
        doctor_id = request.query_params.get("doctor")
        date_str = request.query_params.get("date") or date.today().isoformat()
        if not doctor_id:
            raise BusinessRuleError("doctor parameter is required.")
        doctor = Doctor.objects.for_clinic(self.get_clinic()).filter(pk=doctor_id).first()
        if not doctor:
            raise BusinessRuleError("Doctor not found.")
        appt_date = datetime.strptime(date_str[:10], "%Y-%m-%d").date()
        slots = get_free_slots(self.get_clinic(), doctor, appt_date)
        return api_success({"date": appt_date.isoformat(), "slots": slots})

    @action(detail=False, methods=["get"])
    def calendar(self, request):
        start_str = (request.query_params.get("start") or "")[:10]
        end_str = (request.query_params.get("end") or "")[:10]
        qs = self.get_queryset()
        if start_str:
            qs = qs.filter(date__gte=start_str)
        if end_str:
            qs = qs.filter(date__lte=end_str)
        doctor_id = request.query_params.get("doctor")
        if doctor_id:
            qs = qs.filter(doctor_id=doctor_id)

        events = [
            {
                "id": str(a.pk),
                "title": f"{a.patient.full_name} ({a.doctor.full_name})",
                "start": f"{a.date.isoformat()}T{a.start_time:%H:%M:%S}",
                "end": f"{a.date.isoformat()}T{a.end_time:%H:%M:%S}",
                "color": STATUS_COLORS.get(a.status, "#16845B"),
                "extendedProps": {
                    "status": a.status,
                    "patient_name": a.patient.full_name,
                    "patient_id": str(a.patient_id),
                    "doctor_name": a.doctor.full_name,
                    "type": a.appointment_type,
                },
            }
            for a in qs[:500]
        ]
        return Response(events)
