from django.urls import include, path

urlpatterns = [
    path("", include("apps.core.api_urls")),
    path("", include("apps.accounts.api_urls")),
    path("", include("apps.clinic.api_urls")),
    path("", include("apps.staff.api_urls")),
    path("", include("apps.patients.api_urls")),
    path("", include("apps.appointments.api_urls")),
    path("", include("apps.queue.api_urls")),
    path("", include("apps.consultation.api_urls")),
    path("", include("apps.examinations.api_urls")),
    path("", include("apps.prescriptions.api_urls")),
    path("", include("apps.followups.api_urls")),
    path("", include("apps.inventory.api_urls")),
    path("", include("apps.suppliers.api_urls")),
    path("", include("apps.optical.api_urls")),
    path("", include("apps.billing.api_urls")),
    path("", include("apps.cashregister.api_urls")),
    path("", include("apps.expenses.api_urls")),
    path("", include("apps.reports.api_urls")),
    path("", include("apps.notifications.api_urls")),
    path("", include("apps.search.api_urls")),
]
