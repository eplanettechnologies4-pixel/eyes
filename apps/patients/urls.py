from django.urls import path

from . import views

app_name = "patients"

urlpatterns = [
    path("", views.PatientListView.as_view(), name="patient_list"),
    path("new/", views.PatientCreateView.as_view(), name="patient_create"),
    path("medical-history/", views.MedicalHistoryDirectoryView.as_view(), name="medical_history_directory"),
    path("<uuid:pk>/", views.PatientDetailView.as_view(), name="patient_detail"),
    path("<uuid:pk>/edit/", views.PatientEditView.as_view(), name="patient_edit"),
    path("<uuid:pk>/print/", views.PatientPrintCardView.as_view(), name="patient_print"),
]
