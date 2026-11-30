from django.urls import path

from . import views

app_name = "queue"

urlpatterns = [
    path("", views.QueueBoardView.as_view(), name="queue_board"),
    path("<uuid:pk>/print/", views.TokenPrintView.as_view(), name="token_print"),
]
