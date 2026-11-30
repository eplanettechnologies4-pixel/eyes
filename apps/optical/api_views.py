from decimal import Decimal
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.exceptions import BusinessRuleError, api_success
from apps.core.mixins import BaseClinicModelViewSet
from apps.core.pdf import pdf_response
from .models import OpticalOrder
from .serializers import OpticalOrderSerializer
from .services import add_optical_payment, create_optical_order, transition_optical_order_status


class OpticalOrderViewSet(BaseClinicModelViewSet):
    queryset = OpticalOrder.objects.select_related("patient", "prescription", "doctor", "invoice").prefetch_related("items__product", "status_history")
    serializer_class = OpticalOrderSerializer
    module_name = "optical"
    filterset_fields = ["status", "patient", "order_date"]
    search_fields = ["order_number", "patient__full_name", "patient__patient_id", "patient__phone"]
    ordering_fields = ["order_date", "expected_delivery", "total", "status"]
    permission_action_map = {"status_change": "edit", "payment": "manage_payments", "receipt": "print"}

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = dict(ser.validated_data)
        order = create_optical_order(
            self.get_clinic(),
            patient=data["patient"],
            items=data["items"],
            prescription=data.get("prescription"),
            doctor=data.get("doctor"),
            discount=data.get("discount", Decimal("0.00")),
            advance_paid=data.get("advance_paid", Decimal("0.00")),
            payment_method=request.data.get("payment_method", "Cash"),
            expected_delivery=data.get("expected_delivery"),
            lens_specifications=data.get("lens_specifications"),
            notes=data.get("notes", ""),
            user=request.user,
        )
        return Response({"success": True, "data": self.get_serializer(order).data, "message": "Optical order created."}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="status")
    def status_change(self, request, pk=None):
        order = self.get_object()
        to_status = request.data.get("status")
        if not to_status:
            raise BusinessRuleError("status is required.")
        order = transition_optical_order_status(order, to_status=to_status, note=request.data.get("note", ""), user=request.user)
        return api_success(OpticalOrderSerializer(order).data, message=f"Order moved to {to_status}.")

    @action(detail=True, methods=["post"])
    def payment(self, request, pk=None):
        order = self.get_object()
        amt = Decimal(str(request.data.get("amount") or 0))
        add_optical_payment(
            order,
            amount=amt,
            method=request.data.get("method", "Cash"),
            reference=request.data.get("reference_no", ""),
            user=request.user,
        )
        order.refresh_from_db()
        return api_success(OpticalOrderSerializer(order).data, message="Payment recorded.")

    @action(detail=True, methods=["get"])
    def receipt(self, request, pk=None):
        order = self.get_object()
        ctx = {"order": order, "clinic": self.get_clinic()}
        return pdf_response(
            "optical/print_receipt.html",
            ctx,
            f"optical-{order.order_number}.pdf",
            inline=False,
            user=request.user,
            model_name="OpticalOrder",
            object_id=str(order.pk),
        )
