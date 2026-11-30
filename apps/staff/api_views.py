from rest_framework.decorators import action

from apps.core.exceptions import api_success
from apps.core.mixins import BaseClinicModelViewSet
from .models import Doctor, DoctorSchedule, StaffProfile
from .serializers import DoctorScheduleSerializer, DoctorSerializer, StaffProfileSerializer


class DoctorViewSet(BaseClinicModelViewSet):
    queryset = Doctor.objects.select_related("user").prefetch_related("schedules")
    serializer_class = DoctorSerializer
    module_name = "staff"
    filterset_fields = ["is_available"]
    search_fields = ["staff_id", "user__first_name", "user__last_name", "specialization"]

    @action(detail=True, methods=["post"])
    def toggle_availability(self, request, pk=None):
        doctor = self.get_object()
        doctor.is_available = not doctor.is_available
        doctor.updated_by = request.user
        doctor.save(update_fields=["is_available", "updated_by", "updated_at"])
        return api_success({"is_available": doctor.is_available}, message="Availability updated.")

    @action(detail=True, methods=["post"])
    def save_schedule(self, request, pk=None):
        doctor = self.get_object()
        items = request.data.get("schedules", [])
        for item in items:
            weekday = int(item["weekday"])
            DoctorSchedule.objects.update_or_create(
                clinic=self.get_clinic(),
                doctor=doctor,
                weekday=weekday,
                defaults={
                    "start_time": item["start_time"],
                    "end_time": item["end_time"],
                    "slot_minutes": int(item.get("slot_minutes", 20)),
                    "is_working": bool(item.get("is_working", True)),
                    "updated_by": request.user,
                },
            )
        return api_success(DoctorScheduleSerializer(doctor.schedules.all(), many=True).data, message="Schedule saved.")


class StaffProfileViewSet(BaseClinicModelViewSet):
    queryset = StaffProfile.objects.select_related("user", "user__role")
    serializer_class = StaffProfileSerializer
    module_name = "staff"
    filterset_fields = ["department", "status"]
    search_fields = ["staff_id", "user__first_name", "user__last_name", "department"]
