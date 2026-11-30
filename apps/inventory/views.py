from django.shortcuts import get_object_or_404, render
from django.views import View

from apps.core.permissions import ModulePermissionMixin
from apps.suppliers.models import Supplier
from .models import Product


class InventoryListView(ModulePermissionMixin, View):
    module_name = "inventory"

    def get(self, request):
        clinic = request.user.clinic
        suppliers = Supplier.objects.for_clinic(clinic).filter(is_active=True)
        return render(
            request,
            "inventory/list.html",
            {
                "page_breadcrumb": "Inventory",
                "categories": Product.CATEGORY_CHOICES,
                "suppliers": suppliers,
            },
        )


class InventoryDetailView(ModulePermissionMixin, View):
    module_name = "inventory"

    def get(self, request, pk):
        clinic = request.user.clinic
        product = get_object_or_404(Product.objects.for_clinic(clinic).select_related("supplier"), pk=pk)
        movements = product.movements.filter(is_deleted=False).select_related("performed_by").order_by("-created_at")[:50]
        return render(
            request,
            "inventory/detail.html",
            {"page_breadcrumb": product.name, "product": product, "movements": movements},
        )
