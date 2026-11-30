from decimal import Decimal
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.audit import log_audit
from apps.core.exceptions import BusinessRuleError, api_success
from apps.core.mixins import BaseClinicModelViewSet, ClinicScopedQuerysetMixin
from apps.core.pdf import pdf_response
from apps.core.permissions import ModulePermission
from .models import Invoice, Payment
from .serializers import InvoiceSerializer, PaymentSerializer, RefundSerializer
from .services import create_invoice, record_payment, record_refund, update_invoice_items


class InvoiceViewSet(BaseClinicModelViewSet):
    queryset = Invoice.objects.select_related("patient", "doctor", "doctor__user", "visit").prefetch_related("items", "payments", "refunds")
    serializer_class = InvoiceSerializer
    module_name = "billing"
    filterset_fields = ["status", "patient", "doctor", "invoice_date"]
    search_fields = ["invoice_number", "patient__full_name", "patient__patient_id", "patient__phone"]
    ordering_fields = ["invoice_date", "grand_total", "status"]
    permission_action_map = {"payments": "manage_payments", "pdf": "print", "cancel": "edit"}

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = dict(ser.validated_data)
        inv = create_invoice(
            self.get_clinic(),
            patient=data["patient"],
            items=data["items"],
            doctor=data.get("doctor"),
            visit=data.get("visit"),
            invoice_date=data.get("invoice_date"),
            discount_amount=data.get("discount_amount", Decimal("0.00")),
            discount_percent=data.get("discount_percent", Decimal("0.00")),
            notes=data.get("notes", ""),
            payments=request.data.get("payments") or [],
            user=request.user,
        )
        return Response({"success": True, "data": self.get_serializer(inv).data, "message": "Invoice created."}, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        invoice = self.get_object()
        ser = self.get_serializer(invoice, data=request.data, partial=kwargs.get("partial", False))
        ser.is_valid(raise_exception=True)
        data = dict(ser.validated_data)
        items = data.get("items")
        if items is not None:
            invoice = update_invoice_items(
                invoice,
                items=items,
                discount_amount=data.get("discount_amount"),
                discount_percent=data.get("discount_percent"),
                notes=data.get("notes"),
                user=request.user,
            )
        else:
            invoice = ser.save(updated_by=request.user)
        return api_success(self.get_serializer(invoice).data, message="Invoice updated.")

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        invoice = self.get_object()
        if invoice.paid_amount > 0:
            raise BusinessRuleError("Cannot cancel an invoice with recorded payments. Refund payments first.")
        reason = (request.data.get("reason") or "").strip()
        if not reason:
            raise BusinessRuleError("Cancellation reason is required.", fields={"reason": ["Required."]})
        invoice.status = "Cancelled"
        invoice.cancelled_reason = reason
        invoice.updated_by = request.user
        invoice.save(update_fields=["status", "cancelled_reason", "updated_by", "updated_at"])
        log_audit(action="cancel", model="Invoice", object_id=str(invoice.pk), after={"reason": reason}, user=request.user)
        return api_success(InvoiceSerializer(invoice).data, message="Invoice cancelled.")

    @action(detail=True, methods=["post"])
    def payments(self, request, pk=None):
        invoice = self.get_object()
        lines = request.data.get("payments")
        if not lines:
            lines = [request.data]
        created = []
        for line in lines:
            amt = Decimal(str(line.get("amount") or 0))
            if amt > 0:
                pay = record_payment(
                    invoice=invoice,
                    amount=amt,
                    method=line.get("method", "Cash"),
                    reference_no=line.get("reference_no", ""),
                    idempotency_key=line.get("idempotency_key", ""),
                    user=request.user,
                )
                created.append(pay)
        if not created:
            raise BusinessRuleError("Payment amount must be greater than zero.")
        invoice.refresh_from_db()
        return api_success(
            {"invoice": InvoiceSerializer(invoice).data, "payments": PaymentSerializer(created, many=True).data},
            message="Payment recorded.",
        )

    @action(detail=True, methods=["get"])
    def pdf(self, request, pk=None):
        invoice = self.get_object()
        return pdf_response(
            "billing/print_invoice.html",
            {"invoice": invoice, "clinic": self.get_clinic()},
            f"invoice-{invoice.invoice_number}.pdf",
            inline=False,
            user=request.user,
            model_name="Invoice",
            object_id=str(invoice.pk),
        )


class PaymentViewSet(ClinicScopedQuerysetMixin, viewsets.ReadOnlyModelViewSet):
    queryset = Payment.objects.select_related("invoice", "patient", "received_by")
    serializer_class = PaymentSerializer
    permission_classes = [ModulePermission]
    module_name = "billing"
    filterset_fields = ["method", "patient", "invoice"]
    search_fields = ["receipt_number", "invoice__invoice_number", "patient__full_name", "reference_no"]
    permission_action_map = {"refund": "refund", "receipt": "print"}

    @action(detail=True, methods=["get"])
    def receipt(self, request, pk=None):
        payment = self.get_object()
        return pdf_response(
            "billing/print_receipt.html",
            {"payment": payment, "invoice": payment.invoice, "clinic": self.get_clinic()},
            f"receipt-{payment.receipt_number}.pdf",
            inline=False,
            user=request.user,
            model_name="Payment",
            object_id=str(payment.pk),
        )

    @action(detail=True, methods=["post"])
    def refund(self, request, pk=None):
        payment = self.get_object()
        refund = record_refund(
            payment=payment,
            amount=Decimal(str(request.data.get("amount") or payment.amount)),
            reason=request.data.get("reason", ""),
            method=request.data.get("method"),
            user=request.user,
        )
        return api_success(RefundSerializer(refund).data, message="Refund processed.")
