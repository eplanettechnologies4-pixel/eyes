from rest_framework import serializers

from .models import PurchaseItem, PurchaseOrder, Supplier, SupplierPayment


class SupplierSerializer(serializers.ModelSerializer):
    total_purchases = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    total_paid = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    outstanding_payable = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = Supplier
        fields = [
            "id",
            "supplier_code",
            "company_name",
            "contact_person",
            "phone",
            "email",
            "address",
            "is_active",
            "total_purchases",
            "total_paid",
            "outstanding_payable",
        ]
        read_only_fields = ["supplier_code"]


class PurchaseItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)

    class Meta:
        model = PurchaseItem
        fields = ["id", "product", "product_name", "product_sku", "quantity", "received_quantity", "unit_cost", "discount", "line_total"]
        read_only_fields = ["received_quantity", "line_total"]


class PurchaseOrderSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(source="supplier.company_name", read_only=True)
    balance = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    items = PurchaseItemSerializer(many=True)

    class Meta:
        model = PurchaseOrder
        fields = [
            "id",
            "po_number",
            "supplier",
            "supplier_name",
            "order_date",
            "expected_arrival",
            "status",
            "subtotal",
            "discount",
            "total",
            "paid_amount",
            "balance",
            "notes",
            "items",
        ]
        read_only_fields = ["po_number", "subtotal", "total", "paid_amount", "status"]


class SupplierPaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupplierPayment
        fields = ["id", "supplier", "purchase_order", "amount", "method", "date", "reference"]
