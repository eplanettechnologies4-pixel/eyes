from django.shortcuts import render
from django.views import View

from apps.core.permissions import ModulePermissionMixin
from apps.staff.models import Doctor
from .services import sync_followup_statuses


class FollowUpListView(ModulePermissionMixin, View):
    module_name = "followups"

    def get(self, request):
        clinic = request.user.clinic
        sync_followup_statuses(clinic)
        doctors = Doctor.objects.for_clinic(clinic).select_related("user")
        return render(
            request,
            "followups/list.html",
            {"page_breadcrumb": "Follow-ups", "doctors": doctors},
        )
