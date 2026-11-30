import copy
import sys
import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command

User = get_user_model()


@pytest.fixture(autouse=True)
def _py314_django_context_copy_compat(monkeypatch):
    """Django 5.1 BaseContext.__copy__ uses copy(super()), which raises on Python 3.14 in test client signal."""
    if sys.version_info >= (3, 14):
        from django.template.context import BaseContext

        def _safe_copy(self):
            dup = object.__new__(self.__class__)
            dup.__dict__.update(self.__dict__)
            dup.dicts = self.dicts[:]
            return dup

        monkeypatch.setattr(BaseContext, "__copy__", _safe_copy)


@pytest.mark.django_db
def test_all_sidebar_pages_and_apis_render_cleanly(client):
    call_command("seed_demo")
    admin = User.objects.get(username="admin")
    client.force_login(admin)

    pages = [
        "/",
        "/patients/",
        "/patients/new/",
        "/patients/medical-history/",
        "/appointments/",
        "/queue/",
        "/consultation/",
        "/examinations/",
        "/examinations/new/",
        "/prescriptions/",
        "/prescriptions/new/",
        "/followups/",
        "/optical/orders/",
        "/optical/orders/new/",
        "/optical/catalog/",
        "/optical/sales/",
        "/inventory/",
        "/suppliers/",
        "/suppliers/purchases/",
        "/billing/invoices/",
        "/billing/invoices/new/",
        "/billing/payments/",
        "/expenses/",
        "/cash-register/",
        "/staff/",
        "/reports/",
        "/notifications/",
        "/settings/",
        "/accounts/profile/",
        "/accounts/change-password/",
        "/api/docs/",
        "/api/redoc/",
    ]
    for url in pages:
        resp = client.get(url)
        assert resp.status_code == 200, f"GET {url} returned {resp.status_code}"

    apis = [
        "/api/v1/health/",
        "/api/v1/dashboard/summary/",
        "/api/v1/dashboard/revenue/?range=daily",
        "/api/v1/dashboard/patient-flow/",
        "/api/v1/dashboard/schedule/",
        "/api/v1/dashboard/doctors/",
        "/api/v1/dashboard/pending-payments/",
        "/api/v1/dashboard/optical-overview/",
        "/api/v1/dashboard/recent-activity/",
        "/api/v1/search/?q=Lahore",
        "/api/v1/reports/patients/",
        "/api/v1/reports/appointments/",
        "/api/v1/reports/revenue/",
        "/api/v1/reports/optical/",
        "/api/v1/reports/expenses/",
        "/api/v1/reports/profit-loss/",
        "/api/v1/patients/export/",
        "/api/v1/expenses/export/?format=xlsx",
        "/api/schema/",
    ]
    for url in apis:
        resp = client.get(url)
        assert resp.status_code == 200, f"GET {url} returned {resp.status_code}"
