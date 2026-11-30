from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views import View

from apps.accounts.models import Role
from apps.core.permissions import ModulePermissionMixin
from .models import Doctor, StaffProfile

User = get_user_model()


class StaffListView(ModulePermissionMixin, View):
    module_name = "staff"

    def get(self, request):
        clinic = request.user.clinic
        doctors = Doctor.objects.for_clinic(clinic).select_related("user").prefetch_related("schedules")
        staff = StaffProfile.objects.for_clinic(clinic).select_related("user", "user__role")
        roles = Role.objects.filter(clinic=clinic)
        return render(
            request,
            "staff/list.html",
            {
                "page_breadcrumb": "Doctors & Staff",
                "doctors": doctors,
                "staff_list": staff,
                "roles": roles,
            },
        )


class DoctorDetailView(ModulePermissionMixin, View):
    module_name = "staff"

    def get(self, request, pk):
        clinic = request.user.clinic
        doctor = get_object_or_404(Doctor.objects.for_clinic(clinic).select_related("user"), pk=pk)
        today = timezone.localdate()
        appointments_today = doctor.appointments.filter(date=today, is_deleted=False).select_related("patient").order_by("start_time")
        schedules = doctor.schedules.all().order_by("weekday")
        return render(
            request,
            "staff/doctor_detail.html",
            {
                "page_breadcrumb": doctor.full_name,
                "doctor": doctor,
                "appointments_today": appointments_today,
                "schedules": schedules,
                "weekdays": Doctor._meta.apps.get_model("staff", "DoctorSchedule").WEEKDAYS,
            },
        )
