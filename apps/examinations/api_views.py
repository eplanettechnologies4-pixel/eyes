from rest_framework.decorators import action

from apps.core.exceptions import BusinessRuleError, api_success
from apps.core.mixins import BaseClinicModelViewSet
from .models import DiagnosisCatalog, EyeExamination
from .serializers import DiagnosisCatalogSerializer, EyeExaminationSerializer


COMPARE_FIELDS = [
    ("od_ucva_distance", "OD UCVA Distance"),
    ("os_ucva_distance", "OS UCVA Distance"),
    ("od_bcva", "OD BCVA"),
    ("os_bcva", "OS BCVA"),
    ("od_final_sph", "OD Final SPH"),
    ("od_final_cyl", "OD Final CYL"),
    ("od_final_axis", "OD Final AXIS"),
    ("od_final_add", "OD Final ADD"),
    ("os_final_sph", "OS Final SPH"),
    ("os_final_cyl", "OS Final CYL"),
    ("os_final_axis", "OS Final AXIS"),
    ("os_final_add", "OS Final ADD"),
    ("od_iop", "OD IOP (mmHg)"),
    ("os_iop", "OS IOP (mmHg)"),
]


class DiagnosisCatalogViewSet(BaseClinicModelViewSet):
    queryset = DiagnosisCatalog.objects.all()
    serializer_class = DiagnosisCatalogSerializer
    module_name = "examinations"
    filterset_fields = ["is_active", "category"]
    search_fields = ["name", "code", "category"]


class EyeExaminationViewSet(BaseClinicModelViewSet):
    queryset = EyeExamination.objects.select_related("patient", "doctor", "doctor__user", "visit")
    serializer_class = EyeExaminationSerializer
    module_name = "examinations"
    filterset_fields = ["patient", "doctor", "visit"]
    search_fields = ["patient__full_name", "patient__patient_id", "visit__visit_number"]
    ordering_fields = ["examined_at"]

    @action(detail=True, methods=["get"])
    def compare(self, request, pk=None):
        current = self.get_object()
        with_id = request.query_params.get("with")
        if with_id:
            other = EyeExamination.objects.for_clinic(self.get_clinic()).filter(pk=with_id).first()
        else:
            other = (
                EyeExamination.objects.for_clinic(self.get_clinic())
                .filter(patient=current.patient, examined_at__lt=current.examined_at)
                .order_by("-examined_at")
                .first()
            )
        if not other:
            raise BusinessRuleError("No previous examination found to compare with.")

        rows = []
        for field_name, label in COMPARE_FIELDS:
            v1 = str(getattr(current, field_name) or "")
            v2 = str(getattr(other, field_name) or "")
            rows.append(
                {
                    "field": field_name,
                    "label": label,
                    "current": v1,
                    "previous": v2,
                    "changed": v1 != v2,
                }
            )
        return api_success(
            {
                "current_date": current.examined_at.isoformat(),
                "previous_date": other.examined_at.isoformat(),
                "rows": rows,
            }
        )
