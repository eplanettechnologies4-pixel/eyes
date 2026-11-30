from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views import View

from apps.core.pdf import pdf_response
from apps.core.permissions import ModulePermissionMixin
from .models import CashRegisterDay
from .services import recompute_day_totals


class CashRegisterView(ModulePermissionMixin, View):
    module_name = "cashregister"

    def get(self, request):
        clinic = request.user.clinic
        today = timezone.localdate()
        day = CashRegisterDay.objects.for_clinic(clinic).filter(date=today).first()
        if day:
            recompute_day_totals(day)
        history = CashRegisterDay.objects.for_clinic(clinic).order_by("-date")[:30]
        return render(
            request,
            "cashregister/index.html",
            {"page_breadcrumb": "Cash Register", "today_day": day, "history": history, "today": today},
        )


class CashRegisterPrintView(ModulePermissionMixin, View):
    module_name = "cashregister"
    required_action = "print"

    def get(self, request, pk):
        clinic = request.user.clinic
        day = get_object_or_404(CashRegisterDay.objects.for_clinic(clinic), pk=pk)
        recompute_day_totals(day)
        ctx = {"day": day, "clinic": clinic}
        if request.GET.get("pdf") == "1":
            return pdf_response(
                "cashregister/print_report.html",
                ctx,
                f"cash-closing-{day.date.isoformat()}.pdf",
                user=request.user,
                model_name="CashRegisterDay",
                object_id=str(day.pk),
            )
        return render(request, "cashregister/print_report.html", ctx)
