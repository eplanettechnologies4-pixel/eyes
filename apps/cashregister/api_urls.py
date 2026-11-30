from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import (
    CashRegisterCloseAPIView,
    CashRegisterDepositAPIView,
    CashRegisterOpenAPIView,
    CashRegisterTodayAPIView,
    CashRegisterViewSet,
)

router = DefaultRouter()
router.register("cash-register", CashRegisterViewSet, basename="cash-register")

urlpatterns = [
    path("cash-register/today/", CashRegisterTodayAPIView.as_view(), name="api-cash-today"),
    path("cash-register/open/", CashRegisterOpenAPIView.as_view(), name="api-cash-open"),
    path("cash-register/deposit/", CashRegisterDepositAPIView.as_view(), name="api-cash-deposit"),
    path("cash-register/close/", CashRegisterCloseAPIView.as_view(), name="api-cash-close"),
    path("", include(router.urls)),
]
