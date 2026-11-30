from django.urls import path

from . import views

app_name = "optical"

urlpatterns = [
    path("", views.OpticalOrderListView.as_view(), name="optical_home"),
    path("orders/", views.OpticalOrderListView.as_view(), name="optical_order_list"),
    path("orders/new/", views.OpticalOrderWizardView.as_view(), name="optical_order_wizard"),
    path("orders/<uuid:pk>/", views.OpticalOrderDetailView.as_view(), name="optical_order_detail"),
    path("orders/<uuid:pk>/print/", views.OpticalOrderPrintView.as_view(), name="optical_order_print"),
    path("catalog/", views.OpticalCatalogView.as_view(), name="optical_catalog"),
    path("sales/", views.OpticalSalesView.as_view(), name="optical_sales"),
]
