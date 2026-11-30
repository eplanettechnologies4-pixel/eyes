from django.db.models import F, Sum
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views import View

from apps.core.pdf import pdf_response
from apps.core.permissions import ModulePermissionMixin
from apps.inventory.models import Product
from .models import OpticalOrder


class OpticalOrderListView(ModulePermissionMixin, View):
    module_name = "optical"

    def get(self, request):
        clinic = request.user.clinic
        today = timezone.localdate()
        orders = OpticalOrder.objects.for_clinic(clinic)
        today_sales = orders.filter(order_date=today).exclude(status="Cancelled").aggregate(total=Sum("total"))["total"] or 0
        frames_stock = Product.objects.for_clinic(clinic).filter(category="Frames", is_active=True).aggregate(total=Sum("stock_quantity"))["total"] or 0
        low_stock_count = Product.objects.for_clinic(clinic).filter(stock_quantity__lte=F("minimum_stock"), is_active=True).count()
        return render(
            request,
            "optical/orders.html",
            {
                "page_breadcrumb": "Optical Orders",
                "today_sales": today_sales,
                "total_orders": orders.count(),
                "pending_orders": orders.filter(status__in=["New", "Processing", "Quality Check"]).count(),
                "ready_orders": orders.filter(status="Ready").count(),
                "frames_stock": frames_stock,
                "low_stock_count": low_stock_count,
                "statuses": OpticalOrder.STATUS_CHOICES,
            },
        )


class OpticalOrderWizardView(ModulePermissionMixin, View):
    module_name = "optical"
    required_action = "create"

    def get(self, request):
        clinic = request.user.clinic
        frames = Product.objects.for_clinic(clinic).filter(category="Frames", is_active=True)
        lenses = Product.objects.for_clinic(clinic).filter(category="Spectacle Lenses", is_active=True)
        extras = Product.objects.for_clinic(clinic).filter(category__in=["Accessories", "Contact Lenses", "Eye Drops/Clinic Supplies"], is_active=True)
        return render(
            request,
            "optical/wizard.html",
            {
                "page_breadcrumb": "New Optical Order",
                "frames": frames,
                "lenses": lenses,
                "extras": extras,
                "default_delivery": (timezone.localdate() + timezone.timedelta(days=3)).isoformat(),
            },
        )


class OpticalOrderDetailView(ModulePermissionMixin, View):
    module_name = "optical"

    def get(self, request, pk):
        clinic = request.user.clinic
        order = get_object_or_404(
            OpticalOrder.objects.for_clinic(clinic)
            .select_related("patient", "prescription", "doctor", "invoice")
            .prefetch_related("items__product", "status_history__changed_by"),
            pk=pk,
        )
        return render(
            request,
            "optical/detail.html",
            {"page_breadcrumb": order.order_number, "order": order, "statuses": OpticalOrder.STATUS_CHOICES},
        )


class OpticalCatalogView(ModulePermissionMixin, View):
    module_name = "optical"

    def get(self, request):
        clinic = request.user.clinic
        frames = Product.objects.for_clinic(clinic).filter(category="Frames", is_active=True).select_related("frame_detail", "supplier")
        lenses = Product.objects.for_clinic(clinic).filter(category="Spectacle Lenses", is_active=True).select_related("lens_detail", "supplier")
        return render(
            request,
            "optical/catalog.html",
            {"page_breadcrumb": "Frames & Lenses", "frames": frames, "lenses": lenses},
        )


class OpticalSalesView(ModulePermissionMixin, View):
    module_name = "optical"

    def get(self, request):
        clinic = request.user.clinic
        orders = OpticalOrder.objects.for_clinic(clinic).select_related("patient", "invoice").order_by("-order_date")[:100]
        return render(request, "optical/sales.html", {"page_breadcrumb": "Optical Sales", "orders": orders})


class OpticalOrderPrintView(ModulePermissionMixin, View):
    module_name = "optical"
    required_action = "print"

    def get(self, request, pk):
        clinic = request.user.clinic
        order = get_object_or_404(
            OpticalOrder.objects.for_clinic(clinic).select_related("patient", "prescription").prefetch_related("items"),
            pk=pk,
        )
        ctx = {"order": order, "clinic": clinic}
        if request.GET.get("pdf") == "1":
            return pdf_response(
                "optical/print_receipt.html",
                ctx,
                f"optical-{order.order_number}.pdf",
                user=request.user,
                model_name="OpticalOrder",
                object_id=str(order.pk),
            )
        return render(request, "optical/print_receipt.html", ctx)
