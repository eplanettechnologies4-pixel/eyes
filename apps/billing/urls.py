from django.urls import path

from . import views

app_name = "billing"

urlpatterns = [
    path("", views.InvoiceListView.as_view(), name="billing_home"),
    path("invoices/", views.InvoiceListView.as_view(), name="invoice_list"),
    path("invoices/new/", views.InvoiceCreateView.as_view(), name="invoice_create"),
    path("invoices/<uuid:pk>/", views.InvoiceDetailView.as_view(), name="invoice_detail"),
    path("invoices/<uuid:pk>/print/", views.InvoicePrintView.as_view(), name="invoice_print"),
    path("payments/", views.PaymentListView.as_view(), name="payment_list"),
    path("payments/<uuid:pk>/print/", views.PaymentReceiptPrintView.as_view(), name="payment_print"),
]
