from django.urls import path

from . import views

app_name = "prescriptions"

urlpatterns = [
    path("", views.PrescriptionListView.as_view(), name="prescription_list"),
    path("new/", views.PrescriptionFormView.as_view(), name="prescription_form"),
    path("<uuid:pk>/", views.PrescriptionDetailView.as_view(), name="prescription_detail"),
    path("<uuid:pk>/edit/", views.PrescriptionFormView.as_view(), name="prescription_edit"),
    path("<uuid:pk>/print/", views.PrescriptionPrintView.as_view(), name="prescription_print"),
]
