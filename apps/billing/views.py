from django.shortcuts import get_object_or_404, render
from django.views import View

from apps.core.pdf import pdf_response
from apps.core.permissions import ModulePermissionMixin
from apps.staff.models import Doctor
from .models import Invoice, InvoiceItem, Payment


class InvoiceListView(ModulePermissionMixin, View):
    module_name = "billing"

    def get(self, request):
        clinic = request.user.clinic
        doctors = Doctor.objects.for_clinic(clinic).select_related("user")
        return render(
            request,
            "billing/invoices.html",
            {"page_breadcrumb": "Billing & Invoices", "doctors": doctors, "statuses": Invoice.STATUS_CHOICES},
        )


class InvoiceCreateView(ModulePermissionMixin, View):
    module_name = "billing"
    required_action = "create"

    def get(self, request):
        clinic = request.user.clinic
        doctors = Doctor.objects.for_clinic(clinic).select_related("user")
        return render(
            request,
            "billing/invoice_form.html",
            {
                "page_breadcrumb": "Create Invoice",
                "doctors": doctors,
                "categories": InvoiceItem.CATEGORY_CHOICES,
                "methods": Payment.METHOD_CHOICES,
                "settings": clinic.settings,
            },
        )


class InvoiceDetailView(ModulePermissionMixin, View):
    module_name = "billing"

    def get(self, request, pk):
        clinic = request.user.clinic
        invoice = get_object_or_404(
            Invoice.objects.for_clinic(clinic)
            .select_related("patient", "doctor", "doctor__user", "visit")
            .prefetch_related("items", "payments__received_by", "refunds"),
            pk=pk,
        )
        return render(
            request,
            "billing/invoice_detail.html",
            {"page_breadcrumb": invoice.invoice_number, "invoice": invoice, "methods": Payment.METHOD_CHOICES},
        )


class InvoicePrintView(ModulePermissionMixin, View):
    module_name = "billing"
    required_action = "print"

    def get(self, request, pk):
        clinic = request.user.clinic
        invoice = get_object_or_404(
            Invoice.objects.for_clinic(clinic).select_related("patient", "doctor", "doctor__user").prefetch_related("items", "payments"),
            pk=pk,
        )
        ctx = {"invoice": invoice, "clinic": clinic}
        if request.GET.get("pdf") == "1":
            return pdf_response("billing/print_invoice.html", ctx, f"invoice-{invoice.invoice_number}.pdf", user=request.user, model_name="Invoice", object_id=str(invoice.pk))
        return render(request, "billing/print_invoice.html", ctx)


class PaymentListView(ModulePermissionMixin, View):
    module_name = "billing"

    def get(self, request):
        return render(
            request,
            "billing/payments.html",
            {"page_breadcrumb": "Payments", "methods": Payment.METHOD_CHOICES},
        )


class PaymentReceiptPrintView(ModulePermissionMixin, View):
    module_name = "billing"
    required_action = "print"

    def get(self, request, pk):
        clinic = request.user.clinic
        payment = get_object_or_404(Payment.objects.for_clinic(clinic).select_related("invoice", "patient", "received_by"), pk=pk)
        ctx = {"payment": payment, "invoice": payment.invoice, "clinic": clinic}
        if request.GET.get("pdf") == "1":
            return pdf_response("billing/print_receipt.html", ctx, f"receipt-{payment.receipt_number}.pdf", user=request.user, model_name="Payment", object_id=str(payment.pk))
        return render(request, "billing/print_receipt.html", ctx)
