from rest_framework import serializers

from .models import FrameDetail, LensDetail, Product, StockMovement


class FrameDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = FrameDetail
        fields = ["frame_type", "color", "size", "material", "gender_target"]


class LensDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = LensDetail
        fields = ["lens_type", "index", "sph_range", "cyl_range", "coating", "tint_color"]


class ProductSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(source="supplier.company_name", read_only=True)
    stock_status = serializers.CharField(read_only=True)
    frame_detail = FrameDetailSerializer(required=False)
    lens_detail = LensDetailSerializer(required=False)

    class Meta:
        model = Product
        fields = [
            "id",
            "sku",
            "barcode",
            "name",
            "category",
            "brand",
            "model",
            "supplier",
            "supplier_name",
            "purchase_price",
            "sale_price",
            "stock_quantity",
            "minimum_stock",
            "unit",
            "expiry_date",
            "is_active",
            "stock_status",
            "frame_detail",
            "lens_detail",
        ]
        read_only_fields = ["stock_quantity"]


class StockMovementSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)
    performed_by_name = serializers.CharField(source="performed_by.display_name", read_only=True)

    class Meta:
        model = StockMovement
        fields = [
            "id",
            "product",
            "product_name",
            "product_sku",
            "movement_type",
            "quantity",
            "unit_cost",
            "balance_after",
            "reference_type",
            "reference_id",
            "batch_no",
            "expiry_date",
            "reason",
            "performed_by_name",
            "created_at",
        ]
