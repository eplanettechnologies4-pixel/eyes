from django.shortcuts import render
from django.views import View

from apps.core.permissions import ModulePermissionMixin


class NotificationListView(ModulePermissionMixin, View):
    module_name = "notifications"

    def get(self, request):
        return render(request, "notifications/list.html", {"page_breadcrumb": "Notifications"})
