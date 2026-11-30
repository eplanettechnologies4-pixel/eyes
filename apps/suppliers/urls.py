from django.urls import path

from . import views

app_name = "suppliers"

urlpatterns = [
    path("", views.SupplierListView.as_view(), name="supplier_list"),
    path("purchases/", views.PurchaseOrderListView.as_view(), name="purchase_order_list"),
    path("purchases/<uuid:pk>/", views.PurchaseOrderDetailView.as_view(), name="purchase_order_detail"),
    path("<uuid:pk>/", views.SupplierDetailView.as_view(), name="supplier_detail"),
]
