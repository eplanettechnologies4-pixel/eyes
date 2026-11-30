from django.contrib.auth import get_user_model
from django.shortcuts import render
from django.views import View

from apps.accounts.constants import MODULES
from apps.accounts.models import Role
from apps.clinic.services import get_clinic_settings
from apps.core.permissions import ModulePermissionMixin
from apps.examinations.models import DiagnosisCatalog
from apps.prescriptions.models import MedicineCatalog
from apps.staff.models import Doctor

User = get_user_model()


class DashboardView(ModulePermissionMixin, View):
    module_name = "dashboard"

    def get(self, request):
        return render(
            request,
            "dashboard/index.html",
            {"page_breadcrumb": "Dashboard"},
        )


class ReportsDashboardView(ModulePermissionMixin, View):
    module_name = "reports"

    def get(self, request):
        clinic = request.user.clinic
        doctors = Doctor.objects.for_clinic(clinic).select_related("user")
        return render(
            request,
            "reports/index.html",
            {"page_breadcrumb": "Reports & Analytics", "doctors": doctors, "active_tab": request.GET.get("tab", "patients")},
        )


class ClinicSettingsView(ModulePermissionMixin, View):
    module_name = "settings"

    def get(self, request):
        clinic = request.user.clinic
        settings_obj = get_clinic_settings(clinic)
        roles = Role.objects.filter(clinic=clinic).prefetch_related("permissions")
        users = User.objects.filter(clinic=clinic).select_related("role")
        diagnoses = DiagnosisCatalog.objects.for_clinic(clinic).order_by("name")
        medicines = MedicineCatalog.objects.for_clinic(clinic).order_by("name")
        return render(
            request,
            "settings/index.html",
            {
                "page_breadcrumb": "Settings",
                "clinic": clinic,
                "settings_obj": settings_obj,
                "roles": roles,
                "modules": MODULES,
                "users_list": users,
                "diagnoses": diagnoses,
                "medicines": medicines,
            },
        )
