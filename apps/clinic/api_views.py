from rest_framework.views import APIView

from apps.core.audit import log_audit
from apps.core.exceptions import api_success
from apps.core.mixins import BaseClinicModelViewSet
from apps.core.permissions import ModulePermission
from .models import Branch
from .serializers import BranchSerializer, ClinicSerializer, ClinicSettingsSerializer
from .services import get_clinic_settings


class ClinicSettingsAPIView(APIView):
    permission_classes = [ModulePermission]
    module_name = "settings"

    def get(self, request):
        clinic = request.user.clinic
        settings_obj = get_clinic_settings(clinic)
        return api_success(ClinicSettingsSerializer(settings_obj).data)

    def patch(self, request):
        clinic = request.user.clinic
        settings_obj = get_clinic_settings(clinic)
        clinic_data = request.data.get("clinic_profile")
        if isinstance(clinic_data, dict):
            c_ser = ClinicSerializer(clinic, data=clinic_data, partial=True)
            c_ser.is_valid(raise_exception=True)
            c_ser.save()

        ser = ClinicSettingsSerializer(settings_obj, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save(updated_by=request.user)
        log_audit(action="update", model="ClinicSettings", object_id=str(settings_obj.pk), user=request.user)
        return api_success(ser.data, message="Clinic settings updated.")


class BranchViewSet(BaseClinicModelViewSet):
    queryset = Branch.objects.all()
    serializer_class = BranchSerializer
    module_name = "settings"
