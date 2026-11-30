from decimal import Decimal
from django.db.models import Count, F, Sum
from django.utils import timezone
from rest_framework.views import APIView

from apps.appointments.models import Appointment
from apps.appointments.serializers import AppointmentSerializer
from apps.billing.models import Invoice, InvoiceItem, Payment, Refund
from apps.core.exceptions import api_success
from apps.core.exports import csv_export_response, xlsx_export_response
from apps.core.pdf import pdf_response
from apps.core.permissions import ModulePermission
from apps.expenses.models import Expense
from apps.inventory.models import Product
from apps.optical.models import OpticalOrder, OpticalOrderItem
from apps.patients.models import Patient
from .services import (
    get_dashboard_summary,
    get_doctor_cards,
    get_patient_flow,
    get_recent_activity,
    get_revenue_series,
    parse_date_range,
)


class DashboardSummaryAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "dashboard"

    def get(self, request):
        return api_success(get_dashboard_summary(request.user.clinic))


class DashboardRevenueAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "dashboard"

    def get(self, request):
        rng = request.query_params.get("range", "daily")
        return api_success(get_revenue_series(request.user.clinic, rng))


class DashboardPatientFlowAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "dashboard"

    def get(self, request):
        return api_success(get_patient_flow(request.user.clinic))


class DashboardScheduleAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "dashboard"

    def get(self, request):
        qs = (
            Appointment.objects.for_clinic(request.user.clinic)
            .filter(date=timezone.localdate())
            .select_related("patient", "doctor", "doctor__user")
            .order_by("start_time")[:15]
        )
        return api_success(AppointmentSerializer(qs, many=True).data)


class DashboardDoctorsAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "dashboard"

    def get(self, request):
        return api_success(get_doctor_cards(request.user.clinic))


class DashboardPendingPaymentsAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "dashboard"

    def get(self, request):
        invs = (
            Invoice.objects.for_clinic(request.user.clinic)
            .filter(status__in=["Unpaid", "Partially Paid"])
            .select_related("patient")
            .order_by("-invoice_date")[:10]
        )
        data = [
            {
                "invoice_id": str(i.pk),
                "invoice_number": i.invoice_number,
                "patient_id": str(i.patient_id),
                "patient_name": i.patient.full_name,
                "patient_code": i.patient.patient_id,
                "grand_total": str(i.grand_total),
                "balance": str(i.balance),
                "status": i.status,
            }
            for i in invs
        ]
        return api_success(data)


class DashboardOpticalOverviewAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "dashboard"

    def get(self, request):
        qs = OpticalOrder.objects.for_clinic(request.user.clinic)
        low_stock = list(
            Product.objects.for_clinic(request.user.clinic)
            .filter(stock_quantity__lte=F("minimum_stock"), is_active=True)
            .values("id", "sku", "name", "stock_quantity", "minimum_stock")[:8]
        )
        return api_success(
            {
                "New": qs.filter(status="New").count(),
                "Processing": qs.filter(status="Processing").count(),
                "Quality Check": qs.filter(status="Quality Check").count(),
                "Ready": qs.filter(status="Ready").count(),
                "Delivered": qs.filter(status="Delivered").count(),
                "low_stock": low_stock,
            }
        )


class DashboardRecentActivityAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "dashboard"

    def get(self, request):
        return api_success(get_recent_activity(request.user.clinic))


def _maybe_export_report(request, title, headers, rows):
    fmt = request.query_params.get("format")
    if fmt == "csv":
        return csv_export_response(f"{title.lower().replace(' ', '_')}.csv", headers, rows, user=request.user, model_name="Report")
    if fmt == "xlsx":
        return xlsx_export_response(f"{title.lower().replace(' ', '_')}.xlsx", title, headers, rows, user=request.user, model_name="Report")
    if fmt == "pdf":
        return pdf_response(
            "reports/print_report.html",
            {"title": title, "headers": headers, "rows": rows, "clinic": request.user.clinic},
            f"{title.lower().replace(' ', '_')}.pdf",
            user=request.user,
            model_name="Report",
        )
    return None


class PatientReportAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "reports"

    def get(self, request):
        start, end = parse_date_range(request.query_params)
        qs = Patient.objects.for_clinic(request.user.clinic).filter(registration_date__range=(start, end))
        by_gender = list(qs.values("gender").annotate(count=Count("id")))
        by_doctor = list(qs.values("assigned_doctor__user__first_name").annotate(count=Count("id")))
        rows = [[p.patient_id, p.full_name, p.gender, p.city, p.registration_date.isoformat()] for p in qs[:500]]
        exp = _maybe_export_report(request, "Patient Report", ["Patient ID", "Name", "Gender", "City", "Registered"], rows)
        if exp:
            return exp
        return api_success({"total": qs.count(), "by_gender": by_gender, "by_doctor": by_doctor})


class AppointmentReportAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "reports"

    def get(self, request):
        start, end = parse_date_range(request.query_params)
        qs = Appointment.objects.for_clinic(request.user.clinic).filter(date__range=(start, end))
        if request.query_params.get("doctor"):
            qs = qs.filter(doctor_id=request.query_params["doctor"])
        by_status = list(qs.values("status").annotate(count=Count("id")))
        rows = [[a.date.isoformat(), a.start_time.strftime("%H:%M"), a.patient.full_name, a.doctor.full_name, a.appointment_type, a.status] for a in qs.select_related("patient", "doctor", "doctor__user")[:500]]
        exp = _maybe_export_report(request, "Appointment Report", ["Date", "Time", "Patient", "Doctor", "Type", "Status"], rows)
        if exp:
            return exp
        return api_success({"total": qs.count(), "by_status": by_status})


class RevenueReportAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "reports"

    def get(self, request):
        start, end = parse_date_range(request.query_params)
        clinic = request.user.clinic
        payments = Payment.objects.for_clinic(clinic).filter(paid_at__date__range=(start, end))
        if request.query_params.get("method"):
            payments = payments.filter(method=request.query_params["method"])
        total_collected = payments.aggregate(t=Sum("amount"))["t"] or Decimal("0.00")
        by_method = list(payments.values("method").annotate(total=Sum("amount"), count=Count("id")))
        by_service = list(
            InvoiceItem.objects.for_clinic(clinic)
            .filter(invoice__invoice_date__range=(start, end))
            .exclude(invoice__status="Cancelled")
            .values("category")
            .annotate(total=Sum("line_total"))
        )
        rows = [[p.receipt_number, p.paid_at.date().isoformat(), p.patient.full_name, p.method, str(p.amount)] for p in payments.select_related("patient")[:500]]
        exp = _maybe_export_report(request, "Revenue Report", ["Receipt", "Date", "Patient", "Method", "Amount PKR"], rows)
        if exp:
            return exp
        return api_success({"total_collected": str(total_collected), "by_method": by_method, "by_service": by_service})


class OpticalReportAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "reports"

    def get(self, request):
        start, end = parse_date_range(request.query_params)
        clinic = request.user.clinic
        orders = OpticalOrder.objects.for_clinic(clinic).filter(order_date__range=(start, end)).exclude(status="Cancelled")
        total_sales = orders.aggregate(t=Sum("total"))["t"] or Decimal("0.00")
        by_status = list(orders.values("status").annotate(count=Count("id"), total=Sum("total")))
        items = OpticalOrderItem.objects.for_clinic(clinic).filter(order__in=orders).select_related("product")
        est_cost = sum(((i.product.purchase_price * i.quantity) if i.product else Decimal("0.00")) for i in items)
        rows = [[o.order_number, o.order_date.isoformat(), o.patient.full_name, o.status, str(o.total), str(o.balance)] for o in orders.select_related("patient")[:500]]
        exp = _maybe_export_report(request, "Optical Report", ["Order #", "Date", "Patient", "Status", "Total PKR", "Balance PKR"], rows)
        if exp:
            return exp
        return api_success({"total_orders": orders.count(), "total_sales": str(total_sales), "estimated_margin": str(total_sales - est_cost), "by_status": by_status})


class ExpenseReportAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "reports"

    def get(self, request):
        start, end = parse_date_range(request.query_params)
        qs = Expense.objects.for_clinic(request.user.clinic).filter(date__range=(start, end))
        total = qs.aggregate(t=Sum("amount"))["t"] or Decimal("0.00")
        by_category = list(qs.values("category").annotate(total=Sum("amount"), count=Count("id")))
        rows = [[e.expense_id, e.date.isoformat(), e.category, e.description, e.payment_method, str(e.amount)] for e in qs[:500]]
        exp = _maybe_export_report(request, "Expense Report", ["ID", "Date", "Category", "Description", "Method", "Amount PKR"], rows)
        if exp:
            return exp
        return api_success({"total_expenses": str(total), "by_category": by_category})


class ProfitLossReportAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "reports"

    def get(self, request):
        start, end = parse_date_range(request.query_params)
        clinic = request.user.clinic
        income = Payment.objects.for_clinic(clinic).filter(paid_at__date__range=(start, end)).aggregate(t=Sum("amount"))["t"] or Decimal("0.00")
        refunds = Refund.objects.for_clinic(clinic).filter(refunded_at__date__range=(start, end)).aggregate(t=Sum("amount"))["t"] or Decimal("0.00")
        expenses = Expense.objects.for_clinic(clinic).filter(date__range=(start, end)).aggregate(t=Sum("amount"))["t"] or Decimal("0.00")
        net_income = income - refunds
        net_profit = net_income - expenses
        rows = [
            ["Gross Collections", str(income)],
            ["Less: Refunds", str(refunds)],
            ["Net Income", str(net_income)],
            ["Total Operating Expenses", str(expenses)],
            ["Net Profit / Loss", str(net_profit)],
        ]
        exp = _maybe_export_report(request, "Profit & Loss Report", ["Line Item", "Amount (PKR)"], rows)
        if exp:
            return exp
        return api_success(
            {
                "gross_income": str(income),
                "refunds": str(refunds),
                "net_income": str(net_income),
                "expenses": str(expenses),
                "net_profit": str(net_profit),
            }
        )
