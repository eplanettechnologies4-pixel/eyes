from django.urls import path

from . import views

app_name = "staff"

urlpatterns = [
    path("", views.StaffListView.as_view(), name="staff_list"),
    path("doctors/<uuid:pk>/", views.DoctorDetailView.as_view(), name="doctor_detail"),
]
