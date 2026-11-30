from django.urls import path

from . import views

app_name = "followups"

urlpatterns = [
    path("", views.FollowUpListView.as_view(), name="followup_list"),
]
