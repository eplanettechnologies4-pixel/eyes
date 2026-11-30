from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views import View

from apps.core.pdf import pdf_response
from apps.core.permissions import ModulePermissionMixin
from apps.staff.models import Doctor
from .models import Appointment


class AppointmentIndexView(ModulePermissionMixin, View):
    module_name = "appointments"

    def get(self, request):
        clinic = request.user.clinic
        doctors = Doctor.objects.for_clinic(clinic).select_related("user")
        return render(
            request,
            "appointments/index.html",
            {
                "page_breadcrumb": "Appointments",
                "doctors": doctors,
                "today": timezone.localdate().isoformat(),
                "types": Appointment.TYPE_CHOICES,
                "statuses": Appointment.STATUS_CHOICES,
            },
        )


class AppointmentPrintSlipView(ModulePermissionMixin, View):
    module_name = "appointments"
    required_action = "print"

    def get(self, request, pk):
        clinic = request.user.clinic
        appt = get_object_or_404(Appointment.objects.for_clinic(clinic).select_related("patient", "doctor", "doctor__user"), pk=pk)
        ctx = {"appointment": appt, "clinic": clinic}
        if request.GET.get("pdf") == "1":
            return pdf_response(
                "appointments/print_slip.html",
                ctx,
                f"appointment-{appt.pk}.pdf",
                user=request.user,
                model_name="Appointment",
                object_id=str(appt.pk),
            )
        return render(request, "appointments/print_slip.html", ctx)
