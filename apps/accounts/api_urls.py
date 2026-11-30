from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .api_views import (
    AccessLogViewSet,
    AuthChangePasswordAPIView,
    AuthLoginAPIView,
    AuthLogoutAPIView,
    AuthMeAPIView,
    AuthPasswordResetAPIView,
    AuthPasswordResetConfirmAPIView,
    RoleViewSet,
    UserViewSet,
)

router = DefaultRouter()
router.register("users", UserViewSet, basename="user")
router.register("roles", RoleViewSet, basename="role")
router.register("access-logs", AccessLogViewSet, basename="access-log")

urlpatterns = [
    path("auth/login/", AuthLoginAPIView.as_view(), name="api-auth-login"),
    path("auth/logout/", AuthLogoutAPIView.as_view(), name="api-auth-logout"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="api-token-refresh"),
    path("auth/me/", AuthMeAPIView.as_view(), name="api-auth-me"),
    path("auth/change-password/", AuthChangePasswordAPIView.as_view(), name="api-auth-change-password"),
    path("auth/password-reset/", AuthPasswordResetAPIView.as_view(), name="api-auth-password-reset"),
    path("auth/password-reset/confirm/", AuthPasswordResetConfirmAPIView.as_view(), name="api-auth-password-reset-confirm"),
    path("", include(router.urls)),
]
