from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.cashregister.services import ensure_day_not_closed, recompute_day_totals
from apps.clinic.services import generate_formatted_number
from apps.core.audit import log_audit
from apps.core.exceptions import api_success
from apps.core.exports import csv_export_response, xlsx_export_response
from apps.core.mixins import BaseClinicModelViewSet
from .models import Expense
from .serializers import ExpenseSerializer


class ExpenseViewSet(BaseClinicModelViewSet):
    queryset = Expense.objects.select_related("created_by")
    serializer_class = ExpenseSerializer
    module_name = "expenses"
    filterset_fields = ["category", "payment_method", "date"]
    search_fields = ["expense_id", "description", "paid_to", "category"]
    ordering_fields = ["date", "amount", "category"]
    permission_action_map = {"export": "export", "summary": "view"}

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        clinic = self.get_clinic()
        data = dict(ser.validated_data)
        exp_date = data.get("date") or timezone.localdate()
        cash_day = ensure_day_not_closed(clinic, exp_date)
        exp_id = generate_formatted_number(clinic, "expense", "EXP", pad=5)
        exp = Expense.objects.create(
            clinic=clinic,
            expense_id=exp_id,
            cash_register_day=cash_day,
            created_by=request.user,
            updated_by=request.user,
            **data,
        )
        if cash_day:
            recompute_day_totals(cash_day)
        log_audit(action="create", model="Expense", object_id=str(exp.pk), user=request.user, clinic=clinic)
        return Response({"success": True, "data": self.get_serializer(exp).data, "message": "Expense recorded."}, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def summary(self, request):
        from apps.billing.models import Invoice, Payment
        from apps.optical.models import OpticalOrder

        clinic = self.get_clinic()
        income = Payment.objects.for_clinic(clinic).aggregate(t=Sum("amount"))["t"] or Decimal("0.00")
        expenses = Expense.objects.for_clinic(clinic).aggregate(t=Sum("amount"))["t"] or Decimal("0.00")
        optical_sales = OpticalOrder.objects.for_clinic(clinic).exclude(status="Cancelled").aggregate(t=Sum("total"))["t"] or Decimal("0.00")
        receivables = sum(
            (i.balance for i in Invoice.objects.for_clinic(clinic).filter(status__in=["Unpaid", "Partially Paid"])),
            Decimal("0.00"),
        )
        return api_success(
            {
                "total_income": str(income),
                "total_expenses": str(expenses),
                "net_operating_balance": str(income - expenses),
                "outstanding_receivables": str(receivables),
                "optical_sales": str(optical_sales),
            }
        )

    @action(detail=False, methods=["get"])
    def export(self, request):
        qs = self.filter_queryset(self.get_queryset())
        fmt = request.query_params.get("format", "csv")
        headers = ["Expense ID", "Date", "Category", "Description", "Paid To", "Method", "Amount (PKR)"]
        rows = [
            [e.expense_id, e.date.isoformat(), e.category, e.description, e.paid_to, e.payment_method, str(e.amount)]
            for e in qs[:2000]
        ]
        if fmt == "xlsx":
            return xlsx_export_response("expenses.xlsx", "Expenses", headers, rows, user=request.user, model_name="Expense")
        return csv_export_response("expenses.csv", headers, rows, user=request.user, model_name="Expense")
