from django.urls import path

from . import views

app_name = "inventory"

urlpatterns = [
    path("", views.InventoryListView.as_view(), name="inventory_list"),
    path("<uuid:pk>/", views.InventoryDetailView.as_view(), name="inventory_detail"),
]
