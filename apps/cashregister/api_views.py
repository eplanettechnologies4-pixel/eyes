from decimal import Decimal
from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.views import APIView

from apps.core.exceptions import BusinessRuleError, api_success
from apps.core.mixins import BaseClinicModelViewSet
from apps.core.pdf import pdf_response
from apps.core.permissions import ModulePermission
from .models import CashRegisterDay
from .serializers import CashAdjustmentSerializer, CashDepositSerializer, CashRegisterDaySerializer
from .services import adjust_closed_day, close_cash_day, open_cash_day, recompute_day_totals, record_cash_deposit


class CashRegisterTodayAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "cashregister"

    def get(self, request):
        today = timezone.localdate()
        day = CashRegisterDay.objects.filter(clinic=request.user.clinic, date=today, is_deleted=False).first()
        if not day:
            return api_success({"is_open": False, "date": today.isoformat(), "day": None})
        recompute_day_totals(day)
        return api_success({"is_open": day.status == "Open", "date": today.isoformat(), "day": CashRegisterDaySerializer(day).data})


class CashRegisterOpenAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "cashregister"

    def post(self, request):
        opening_cash = Decimal(str(request.data.get("opening_cash") or 0))
        day = open_cash_day(request.user.clinic, opening_cash=opening_cash, user=request.user)
        return api_success(CashRegisterDaySerializer(day).data, message="Cash register opened for today.")


class CashRegisterDepositAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "cashregister"

    def post(self, request):
        day = CashRegisterDay.objects.filter(clinic=request.user.clinic, date=timezone.localdate(), is_deleted=False).first()
        if not day:
            raise BusinessRuleError("Please open today's cash register first.")
        dep = record_cash_deposit(
            day,
            amount=Decimal(str(request.data.get("amount") or 0)),
            bank=request.data.get("bank", "Clinic Bank"),
            reference=request.data.get("reference", ""),
            user=request.user,
        )
        return api_success(CashDepositSerializer(dep).data, message="Cash deposit recorded.")


class CashRegisterCloseAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "cashregister"

    def post(self, request):
        day = CashRegisterDay.objects.filter(clinic=request.user.clinic, date=timezone.localdate(), is_deleted=False).first()
        if not day:
            raise BusinessRuleError("No open cash register found for today.")
        day = close_cash_day(
            day,
            actual_cash=Decimal(str(request.data.get("actual_cash") or 0)),
            notes=request.data.get("notes", ""),
            user=request.user,
        )
        return api_success(CashRegisterDaySerializer(day).data, message="Day closed successfully.")


class CashRegisterViewSet(BaseClinicModelViewSet):
    queryset = CashRegisterDay.objects.prefetch_related("deposits", "adjustments")
    serializer_class = CashRegisterDaySerializer
    module_name = "cashregister"
    permission_action_map = {"adjust": "edit", "report": "print"}

    @action(detail=True, methods=["post"])
    def adjust(self, request, pk=None):
        day = self.get_object()
        adj = adjust_closed_day(
            day,
            amount=Decimal(str(request.data.get("amount") or 0)),
            reason=request.data.get("reason", ""),
            user=request.user,
        )
        return api_success(CashAdjustmentSerializer(adj).data, message="Adjustment recorded.")

    @action(detail=True, methods=["get"])
    def report(self, request, pk=None):
        day = self.get_object()
        recompute_day_totals(day)
        return pdf_response(
            "cashregister/print_report.html",
            {"day": day, "clinic": self.get_clinic()},
            f"cash-closing-{day.date.isoformat()}.pdf",
            inline=False,
            user=request.user,
            model_name="CashRegisterDay",
            object_id=str(day.pk),
        )
