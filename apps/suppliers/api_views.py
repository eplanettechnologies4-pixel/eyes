from decimal import Decimal
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.exceptions import api_success
from apps.core.mixins import BaseClinicModelViewSet
from .models import PurchaseOrder, Supplier
from .serializers import PurchaseOrderSerializer, SupplierPaymentSerializer, SupplierSerializer
from .services import create_purchase_order, create_supplier, receive_purchase_items, record_supplier_payment


class SupplierViewSet(BaseClinicModelViewSet):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    module_name = "suppliers"
    filterset_fields = ["is_active"]
    search_fields = ["supplier_code", "company_name", "contact_person", "phone"]

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        sup = create_supplier(self.get_clinic(), dict(ser.validated_data), user=request.user)
        return Response({"success": True, "data": self.get_serializer(sup).data, "message": "Supplier created."}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def ledger(self, request, pk=None):
        supplier = self.get_object()
        pos = PurchaseOrderSerializer(supplier.purchase_orders.filter(is_deleted=False), many=True).data
        pays = SupplierPaymentSerializer(supplier.payments.filter(is_deleted=False), many=True).data
        return api_success(
            {
                "total_purchases": str(supplier.total_purchases),
                "total_paid": str(supplier.total_paid),
                "outstanding_payable": str(supplier.outstanding_payable),
                "purchase_orders": pos,
                "payments": pays,
            }
        )


class PurchaseOrderViewSet(BaseClinicModelViewSet):
    queryset = PurchaseOrder.objects.select_related("supplier").prefetch_related("items__product")
    serializer_class = PurchaseOrderSerializer
    module_name = "suppliers"
    filterset_fields = ["status", "supplier"]
    search_fields = ["po_number", "supplier__company_name"]
    permission_action_map = {"order": "edit", "receive": "edit", "payment": "manage_payments"}

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = dict(ser.validated_data)
        po = create_purchase_order(
            self.get_clinic(),
            supplier=data["supplier"],
            items=data["items"],
            discount=data.get("discount", Decimal("0.00")),
            order_date=data.get("order_date"),
            expected_arrival=data.get("expected_arrival"),
            notes=data.get("notes", ""),
            user=request.user,
        )
        return Response({"success": True, "data": self.get_serializer(po).data, "message": "Purchase order created."}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def order(self, request, pk=None):
        po = self.get_object()
        po.status = "Ordered"
        po.updated_by = request.user
        po.save(update_fields=["status", "updated_by", "updated_at"])
        return api_success(PurchaseOrderSerializer(po).data, message="Purchase order placed.")

    @action(detail=True, methods=["post"])
    def receive(self, request, pk=None):
        po = self.get_object()
        items = request.data.get("items")
        if not items:
            items = [{"item_id": str(i.pk), "quantity": i.quantity - i.received_quantity} for i in po.items.all()]
        po = receive_purchase_items(po, items, user=request.user)
        return api_success(PurchaseOrderSerializer(po).data, message="Stock received.")

    @action(detail=True, methods=["post"])
    def payment(self, request, pk=None):
        po = self.get_object()
        pay = record_supplier_payment(
            po,
            amount=Decimal(str(request.data.get("amount") or 0)),
            method=request.data.get("method", "Bank Transfer"),
            reference=request.data.get("reference", ""),
            user=request.user,
        )
        return api_success(SupplierPaymentSerializer(pay).data, message="Supplier payment recorded.")
