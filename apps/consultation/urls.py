from django.urls import path

from . import views

app_name = "consultation"

urlpatterns = [
    path("", views.ConsultationListView.as_view(), name="consultation_list"),
    path("start/", views.ConsultationStartView.as_view(), name="consultation_start"),
    path("<uuid:pk>/", views.ConsultationWorkspaceView.as_view(), name="consultation_workspace"),
    path("<uuid:pk>/print/", views.ConsultationPrintView.as_view(), name="consultation_print"),
]
