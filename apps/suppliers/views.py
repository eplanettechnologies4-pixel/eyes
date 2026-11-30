from django.shortcuts import get_object_or_404, render
from django.views import View

from apps.core.permissions import ModulePermissionMixin
from apps.inventory.models import Product
from .models import PurchaseOrder, Supplier


class SupplierListView(ModulePermissionMixin, View):
    module_name = "suppliers"

    def get(self, request):
        return render(request, "suppliers/list.html", {"page_breadcrumb": "Suppliers"})


class SupplierDetailView(ModulePermissionMixin, View):
    module_name = "suppliers"

    def get(self, request, pk):
        clinic = request.user.clinic
        supplier = get_object_or_404(Supplier.objects.for_clinic(clinic), pk=pk)
        pos = supplier.purchase_orders.filter(is_deleted=False).order_by("-order_date")
        payments = supplier.payments.filter(is_deleted=False).order_by("-date")
        return render(
            request,
            "suppliers/detail.html",
            {"page_breadcrumb": supplier.company_name, "supplier": supplier, "pos": pos, "payments": payments},
        )


class PurchaseOrderListView(ModulePermissionMixin, View):
    module_name = "suppliers"

    def get(self, request):
        clinic = request.user.clinic
        suppliers = Supplier.objects.for_clinic(clinic).filter(is_active=True)
        products = Product.objects.for_clinic(clinic).filter(is_active=True)
        return render(
            request,
            "suppliers/purchases.html",
            {"page_breadcrumb": "Purchase Orders", "suppliers": suppliers, "products": products},
        )


class PurchaseOrderDetailView(ModulePermissionMixin, View):
    module_name = "suppliers"

    def get(self, request, pk):
        clinic = request.user.clinic
        po = get_object_or_404(
            PurchaseOrder.objects.for_clinic(clinic).select_related("supplier").prefetch_related("items__product", "payments"),
            pk=pk,
        )
        return render(request, "suppliers/purchase_detail.html", {"page_breadcrumb": po.po_number, "po": po})
