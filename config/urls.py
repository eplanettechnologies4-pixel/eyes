from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

from apps.reports.views import ClinicSettingsView, DashboardView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", DashboardView.as_view(), name="dashboard"),
    path("settings/", ClinicSettingsView.as_view(), name="clinic_settings"),
    path("accounts/", include("apps.accounts.urls")),
    path("patients/", include("apps.patients.urls")),
    path("appointments/", include("apps.appointments.urls")),
    path("queue/", include("apps.queue.urls")),
    path("consultation/", include("apps.consultation.urls")),
    path("examinations/", include("apps.examinations.urls")),
    path("prescriptions/", include("apps.prescriptions.urls")),
    path("followups/", include("apps.followups.urls")),
    path("optical/", include("apps.optical.urls")),
    path("inventory/", include("apps.inventory.urls")),
    path("suppliers/", include("apps.suppliers.urls")),
    path("billing/", include("apps.billing.urls")),
    path("cash-register/", include("apps.cashregister.urls")),
    path("expenses/", include("apps.expenses.urls")),
    path("staff/", include("apps.staff.urls")),
    path("reports/", include("apps.reports.urls")),
    path("notifications/", include("apps.notifications.urls")),
    # API & OpenAPI Docs
    path("api/v1/", include("config.api_urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
