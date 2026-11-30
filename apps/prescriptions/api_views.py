from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.audit import log_audit
from apps.core.exceptions import BusinessRuleError, api_success
from apps.core.mixins import BaseClinicModelViewSet
from apps.core.pdf import pdf_response
from .models import MedicineCatalog, Prescription, PrescriptionItem
from .serializers import MedicineCatalogSerializer, PrescriptionSerializer
from .services import create_prescription


class MedicineCatalogViewSet(BaseClinicModelViewSet):
    queryset = MedicineCatalog.objects.all()
    serializer_class = MedicineCatalogSerializer
    module_name = "prescriptions"
    filterset_fields = ["form", "is_active"]
    search_fields = ["name", "generic_name", "manufacturer"]


class PrescriptionViewSet(BaseClinicModelViewSet):
    queryset = Prescription.objects.select_related("patient", "doctor", "doctor__user", "visit").prefetch_related("items")
    serializer_class = PrescriptionSerializer
    module_name = "prescriptions"
    filterset_fields = ["patient", "doctor", "type", "visit"]
    search_fields = ["prescription_number", "patient__full_name", "patient__patient_id"]
    ordering_fields = ["created_at", "prescription_number"]
    permission_action_map = {"pdf": "print", "send_to_optical": "edit", "compare": "view"}

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = dict(ser.validated_data)
        items = data.pop("items", [])
        rx = create_prescription(self.get_clinic(), data, items, user=request.user)
        return Response({"success": True, "data": self.get_serializer(rx).data, "message": "Prescription saved."}, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        items = serializer.validated_data.pop("items", None)
        rx = serializer.save(updated_by=self.request.user)
        if items is not None:
            rx.items.all().delete()
            for item in items:
                PrescriptionItem.objects.create(
                    clinic=self.get_clinic(),
                    prescription=rx,
                    created_by=self.request.user,
                    updated_by=self.request.user,
                    **item,
                )
        log_audit(action="update", model="Prescription", object_id=str(rx.pk), user=self.request.user)

    @action(detail=True, methods=["get"])
    def pdf(self, request, pk=None):
        rx = self.get_object()
        ctx = {
            "rx": rx,
            "clinic": self.get_clinic(),
            "settings": self.get_clinic().settings,
        }
        return pdf_response(
            "prescriptions/print_prescription.html",
            ctx,
            f"rx-{rx.prescription_number}.pdf",
            inline=False,
            user=request.user,
            model_name="Prescription",
            object_id=str(rx.pk),
        )

    @action(detail=True, methods=["post"], url_path="send-to-optical")
    def send_to_optical(self, request, pk=None):
        from apps.optical.services import create_optical_order_from_prescription

        rx = self.get_object()
        order = create_optical_order_from_prescription(rx, user=request.user)
        return api_success(
            {"order_id": str(order.pk), "order_number": order.order_number},
            message=f"Optical order {order.order_number} created.",
        )

    @action(detail=True, methods=["get"])
    def compare(self, request, pk=None):
        rx = self.get_object()
        with_id = request.query_params.get("with")
        if with_id:
            other = Prescription.objects.for_clinic(self.get_clinic()).filter(pk=with_id).first()
        else:
            other = (
                Prescription.objects.for_clinic(self.get_clinic())
                .filter(patient=rx.patient, created_at__lt=rx.created_at)
                .order_by("-created_at")
                .first()
            )
        if not other:
            raise BusinessRuleError("No previous prescription found to compare.")

        fields = [
            ("od_sph", "OD SPH"),
            ("od_cyl", "OD CYL"),
            ("od_axis", "OD AXIS"),
            ("od_add", "OD ADD"),
            ("os_sph", "OS SPH"),
            ("os_cyl", "OS CYL"),
            ("os_axis", "OS AXIS"),
            ("os_add", "OS ADD"),
            ("pd_distance", "PD Distance"),
            ("pd_near", "PD Near"),
        ]
        rows = [
            {
                "field": f,
                "label": label,
                "current": getattr(rx, f) or "",
                "previous": getattr(other, f) or "",
                "changed": (getattr(rx, f) or "") != (getattr(other, f) or ""),
            }
            for f, label in fields
        ]
        return api_success({"current": rx.prescription_number, "previous": other.prescription_number, "rows": rows})
