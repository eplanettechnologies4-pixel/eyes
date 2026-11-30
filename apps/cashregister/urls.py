from django.urls import path

from . import views

app_name = "cashregister"

urlpatterns = [
    path("", views.CashRegisterView.as_view(), name="cash_register"),
    path("<uuid:pk>/print/", views.CashRegisterPrintView.as_view(), name="cash_register_print"),
]
