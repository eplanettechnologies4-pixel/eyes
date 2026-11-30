from django.urls import path

from .api_views import GlobalSearchAPIView

urlpatterns = [
    path("search/", GlobalSearchAPIView.as_view(), name="api-global-search"),
]
