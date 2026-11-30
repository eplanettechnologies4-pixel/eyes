from django.urls import path

from . import views

app_name = "examinations"

urlpatterns = [
    path("", views.ExaminationListView.as_view(), name="examination_list"),
    path("new/", views.ExaminationFormView.as_view(), name="examination_form"),
    path("<uuid:pk>/", views.ExaminationDetailView.as_view(), name="examination_detail"),
    path("<uuid:pk>/edit/", views.ExaminationFormView.as_view(), name="examination_edit"),
    path("<uuid:pk>/print/", views.ExaminationPrintView.as_view(), name="examination_print"),
]
