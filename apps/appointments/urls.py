from django.urls import path

from . import views

app_name = "appointments"

urlpatterns = [
    path("", views.AppointmentIndexView.as_view(), name="appointment_list"),
    path("<uuid:pk>/print/", views.AppointmentPrintSlipView.as_view(), name="appointment_print"),
]
