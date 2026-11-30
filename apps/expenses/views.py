from django.shortcuts import render
from django.utils import timezone
from django.views import View

from apps.core.permissions import ModulePermissionMixin
from .models import Expense


class ExpenseListView(ModulePermissionMixin, View):
    module_name = "expenses"

    def get(self, request):
        return render(
            request,
            "expenses/list.html",
            {
                "page_breadcrumb": "Expenses",
                "categories": Expense.CATEGORY_CHOICES,
                "methods": Expense.METHOD_CHOICES,
                "today": timezone.localdate().isoformat(),
            },
        )
