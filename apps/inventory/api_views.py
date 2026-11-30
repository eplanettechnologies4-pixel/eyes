from datetime import timedelta
from django.db.models import F, Sum
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.exceptions import BusinessRuleError, api_success
from apps.core.mixins import BaseClinicModelViewSet, ClinicScopedQuerysetMixin
from apps.core.permissions import ModulePermission
from .models import FrameDetail, LensDetail, Product, StockMovement
from .serializers import ProductSerializer, StockMovementSerializer
from .services import record_stock_movement


class ProductViewSet(BaseClinicModelViewSet):
    queryset = Product.objects.select_related("supplier", "frame_detail", "lens_detail")
    serializer_class = ProductSerializer
    module_name = "inventory"
    filterset_fields = ["category", "brand", "is_active", "supplier"]
    search_fields = ["sku", "barcode", "name", "brand", "model"]
    ordering_fields = ["name", "stock_quantity", "sale_price"]

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = dict(ser.validated_data)
        frame_data = data.pop("frame_detail", None)
        lens_data = data.pop("lens_detail", None)
        opening_stock = int(request.data.get("opening_stock") or 0)

        product = Product.objects.create(
            clinic=self.get_clinic(),
            created_by=request.user,
            updated_by=request.user,
            **data,
        )
        if not product.barcode:
            product.barcode = product.sku
            product.save(update_fields=["barcode"])
        if frame_data:
            FrameDetail.objects.create(clinic=self.get_clinic(), product=product, **frame_data)
        if lens_data:
            LensDetail.objects.create(clinic=self.get_clinic(), product=product, **lens_data)
        if opening_stock > 0:
            record_stock_movement(
                product=product,
                movement_type="OPENING",
                signed_quantity=opening_stock,
                reason="Opening balance",
                user=request.user,
            )
            product.refresh_from_db()
        return Response({"success": True, "data": self.get_serializer(product).data, "message": "Product created."}, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        frame_data = serializer.validated_data.pop("frame_detail", None)
        lens_data = serializer.validated_data.pop("lens_detail", None)
        product = serializer.save(updated_by=self.request.user)
        if frame_data:
            FrameDetail.objects.update_or_create(clinic=self.get_clinic(), product=product, defaults=frame_data)
        if lens_data:
            LensDetail.objects.update_or_create(clinic=self.get_clinic(), product=product, defaults=lens_data)

    @action(detail=False, methods=["get"], url_path="low-stock")
    def low_stock(self, request):
        qs = self.get_queryset().filter(stock_quantity__lte=F("minimum_stock"), is_active=True)
        return api_success(ProductSerializer(qs, many=True).data)

    @action(detail=False, methods=["get"], url_path="by-barcode/(?P<code>[^/.]+)")
    def by_barcode(self, request, code=None):
        product = self.get_queryset().filter(barcode=code).first() or self.get_queryset().filter(sku=code).first()
        if not product:
            raise BusinessRuleError(f"No product found with barcode '{code}'.", code="not_found")
        return api_success(ProductSerializer(product).data)


class StockActionAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "inventory"
    movement_type = "STOCK_IN"
    sign = 1
    require_reason = False

    def post(self, request):
        product_id = request.data.get("product")
        qty = int(request.data.get("quantity") or 0)
        reason = (request.data.get("reason") or "").strip()

        if self.movement_type == "ADJUSTMENT":
            if qty == 0:
                raise BusinessRuleError("Adjustment quantity cannot be zero.")
        elif qty <= 0:
            raise BusinessRuleError("Quantity must be greater than zero.")

        if self.require_reason and not reason:
            raise BusinessRuleError("Reason is required for stock adjustments.", fields={"reason": ["Required."]})

        product = Product.objects.for_clinic(request.user.clinic).filter(pk=product_id).first()
        if not product:
            raise BusinessRuleError("Product not found.")

        signed_qty = qty if self.movement_type == "ADJUSTMENT" else qty * self.sign
        mv = record_stock_movement(
            product=product,
            movement_type=self.movement_type,
            signed_quantity=signed_qty,
            batch_no=request.data.get("batch_no", ""),
            reason=reason,
            user=request.user,
        )
        return api_success(StockMovementSerializer(mv).data, message="Stock updated.")


class StockMovementViewSet(ClinicScopedQuerysetMixin, viewsets.ReadOnlyModelViewSet):
    queryset = StockMovement.objects.select_related("product", "performed_by")
    serializer_class = StockMovementSerializer
    permission_classes = [ModulePermission]
    module_name = "inventory"
    filterset_fields = ["product", "movement_type"]
    search_fields = ["product__name", "product__sku", "reason", "batch_no"]


class StockValuationAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "inventory"

    def get(self, request):
        qs = Product.objects.for_clinic(request.user.clinic).filter(is_active=True)
        cost_total = sum((p.purchase_price * max(p.stock_quantity, 0)) for p in qs)
        retail_total = sum((p.sale_price * max(p.stock_quantity, 0)) for p in qs)
        units = qs.aggregate(total=Sum("stock_quantity"))["total"] or 0
        return api_success(
            {
                "total_skus": qs.count(),
                "total_units": units,
                "cost_valuation": str(cost_total),
                "retail_valuation": str(retail_total),
            }
        )


class ExpiringStockAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "inventory"

    def get(self, request):
        days = int(request.query_params.get("days") or 60)
        cutoff = timezone.localdate() + timedelta(days=days)
        qs = Product.objects.for_clinic(request.user.clinic).filter(
            expiry_date__isnull=False, expiry_date__lte=cutoff, is_active=True
        )
        return api_success(ProductSerializer(qs, many=True).data)
