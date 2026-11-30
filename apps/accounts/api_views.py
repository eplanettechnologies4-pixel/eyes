from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.forms import PasswordResetForm, SetPasswordForm
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.audit import log_audit
from apps.core.exceptions import BusinessRuleError, api_success
from apps.core.permissions import ModulePermission
from .models import AccessLog, Role, RolePermission
from .serializers import AccessLogSerializer, RolePermissionSerializer, RoleSerializer, UserSerializer
from .services import record_access_log

User = get_user_model()


class AuthLoginAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        username = request.data.get("username", "")
        password = request.data.get("password", "")
        user = authenticate(request, username=username, password=password)
        if not user or not user.is_active:
            raise BusinessRuleError("Invalid credentials or inactive account.", code="authentication_failed")

        login(request, user)
        record_access_log(user, "api_login", request=request)
        log_audit(action="login", model="User", object_id=str(user.pk), user=user, clinic=user.clinic)

        refresh = RefreshToken.for_user(user)
        return api_success(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserSerializer(user).data,
                "permissions": user.get_permissions_dict(),
                "landing_url": user.get_landing_url(),
            },
            message="Login successful.",
        )


class AuthLogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        record_access_log(request.user, "api_logout", request=request)
        logout(request)
        return api_success(message="Logged out successfully.")


class AuthMeAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        return api_success(
            {
                "user": UserSerializer(user).data,
                "permissions": user.get_permissions_dict(),
                "landing_url": user.get_landing_url(),
            }
        )


class AuthChangePasswordAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        old_password = request.data.get("old_password", "")
        new_password = request.data.get("new_password", "")
        if not request.user.check_password(old_password):
            raise BusinessRuleError("Current password is incorrect.", fields={"old_password": ["Incorrect password."]})
        if len(new_password) < 8:
            raise BusinessRuleError("New password must be at least 8 characters.", fields={"new_password": ["Too short."]})
        request.user.set_password(new_password)
        request.user.save()
        log_audit(action="change_password", model="User", object_id=str(request.user.pk), user=request.user)
        return api_success(message="Password updated.")


class AuthPasswordResetAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        form = PasswordResetForm(data={"email": request.data.get("email", "")})
        if form.is_valid():
            form.save(request=request)
        return api_success(message="If an account matches that email, a reset link has been sent.")


class AuthPasswordResetConfirmAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        uidb64 = request.data.get("uid", "")
        token = request.data.get("token", "")
        new_password = request.data.get("new_password", "")
        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = User.objects.get(pk=uid)
        except Exception:
            raise BusinessRuleError("Invalid reset link.")
        if not default_token_generator.check_token(user, token):
            raise BusinessRuleError("Reset token is invalid or expired.")
        form = SetPasswordForm(user, {"new_password1": new_password, "new_password2": new_password})
        if not form.is_valid():
            raise BusinessRuleError("Invalid password.", fields=form.errors)
        form.save()
        return api_success(message="Password reset successfully.")


class UserViewSet(viewsets.ModelViewSet):
    serializer_class = UserSerializer
    permission_classes = [ModulePermission]
    module_name = "settings"
    filterset_fields = ["is_active", "role"]
    search_fields = ["username", "first_name", "last_name", "email", "phone"]
    ordering_fields = ["username", "first_name", "last_login"]

    def get_queryset(self):
        clinic = getattr(self.request.user, "clinic", None)
        if clinic is None:
            return User.objects.none()
        return User.objects.filter(clinic=clinic).select_related("role", "branch")

    def perform_create(self, serializer):
        user = serializer.save(clinic=self.request.user.clinic)
        log_audit(action="create", model="User", object_id=str(user.pk), user=self.request.user)

    def perform_update(self, serializer):
        user = serializer.save()
        log_audit(action="update", model="User", object_id=str(user.pk), user=self.request.user)


class RoleViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = RoleSerializer
    permission_classes = [ModulePermission]
    module_name = "settings"

    def get_queryset(self):
        clinic = getattr(self.request.user, "clinic", None)
        if clinic is None:
            return Role.objects.filter(clinic__isnull=True)
        return Role.objects.filter(clinic=clinic).prefetch_related("permissions")

    @action(detail=True, methods=["get", "patch"], url_path="permissions")
    def permissions(self, request, pk=None):
        role = self.get_object()
        if request.method == "GET":
            qs = RolePermission.objects.filter(role=role, is_deleted=False).order_by("module")
            return api_success(RolePermissionSerializer(qs, many=True).data)

        items = request.data.get("permissions", [])
        if not isinstance(items, list):
            raise BusinessRuleError("Expected a list under 'permissions'.")

        for item in items:
            module = item.get("module")
            rp = RolePermission.objects.filter(role=role, module=module).first()
            if rp:
                for field in (
                    "can_view",
                    "can_create",
                    "can_edit",
                    "can_delete",
                    "can_print",
                    "can_export",
                    "can_discount",
                    "can_refund",
                    "can_manage_payments",
                ):
                    if field in item:
                        setattr(rp, field, bool(item[field]))
                rp.save()

        log_audit(action="update", model="RolePermission", object_id=str(role.pk), user=request.user)
        qs = RolePermission.objects.filter(role=role, is_deleted=False).order_by("module")
        return api_success(RolePermissionSerializer(qs, many=True).data, message="Permissions updated.")


class AccessLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AccessLogSerializer
    permission_classes = [ModulePermission]
    module_name = "settings"

    def get_queryset(self):
        clinic = getattr(self.request.user, "clinic", None)
        if clinic is None:
            return AccessLog.objects.none()
        return AccessLog.objects.filter(clinic=clinic).select_related("user")
