from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views import View

from apps.core.pdf import pdf_response
from apps.core.permissions import ModulePermissionMixin
from apps.staff.models import Doctor
from .models import QueueToken


class QueueBoardView(ModulePermissionMixin, View):
    module_name = "queue"

    def get(self, request):
        clinic = request.user.clinic
        doctors = Doctor.objects.for_clinic(clinic).select_related("user")
        return render(
            request,
            "queue/board.html",
            {
                "page_breadcrumb": "Patient Queue",
                "doctors": doctors,
                "today": timezone.localdate().isoformat(),
            },
        )


class TokenPrintView(ModulePermissionMixin, View):
    module_name = "queue"
    required_action = "print"

    def get(self, request, pk):
        clinic = request.user.clinic
        token = get_object_or_404(QueueToken.objects.for_clinic(clinic).select_related("patient", "doctor", "doctor__user"), pk=pk)
        ctx = {"token": token, "clinic": clinic}
        if request.GET.get("pdf") == "1":
            return pdf_response(
                "queue/print_token.html",
                ctx,
                f"token-{token.token_number}.pdf",
                user=request.user,
                model_name="QueueToken",
                object_id=str(token.pk),
            )
        return render(request, "queue/print_token.html", ctx)
