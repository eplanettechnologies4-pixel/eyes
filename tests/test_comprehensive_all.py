from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient

from apps.appointments.models import Appointment
from apps.billing.models import Invoice, Payment
from apps.cashregister.models import CashRegisterDay
from apps.consultation.models import Visit
from apps.examinations.models import EyeExamination
from apps.followups.models import FollowUp
from apps.inventory.models import Product
from apps.optical.models import OpticalOrder
from apps.patients.models import Patient
from apps.prescriptions.models import Prescription
from apps.queue.models import QueueToken
from apps.staff.models import Doctor
from apps.suppliers.models import PurchaseOrder, Supplier

User = get_user_model()


@pytest.fixture
def seeded_env(db):
    call_command("seed_demo")
    return {
        "admin": User.objects.get(username="admin"),
        "doctor": User.objects.get(username="doctor"),
        "reception": User.objects.get(username="reception"),
        "optician": User.objects.get(username="optician"),
        "accountant": User.objects.get(username="accountant"),
    }


def test_all_detail_print_and_pdf_views(client, seeded_env):
    client.force_login(seeded_env["admin"])

    patient = Patient.objects.first()
    appt = Appointment.objects.first()
    token = QueueToken.objects.first()
    visit = Visit.objects.first()
    exam = EyeExamination.objects.first()
    rx = Prescription.objects.first()
    order = OpticalOrder.objects.first()
    product = Product.objects.first()
    supplier = Supplier.objects.first()
    po = PurchaseOrder.objects.first()
    invoice = Invoice.objects.first()
    payment = Payment.objects.first()
    cash_day = CashRegisterDay.objects.first()
    doctor = Doctor.objects.first()

    detail_and_print_urls = [
        f"/patients/{patient.pk}/",
        f"/patients/{patient.pk}/edit/",
        f"/patients/{patient.pk}/print/",
        f"/patients/{patient.pk}/print/?pdf=1",
        f"/appointments/{appt.pk}/print/",
        f"/appointments/{appt.pk}/print/?pdf=1",
        f"/queue/{token.pk}/print/",
        f"/queue/{token.pk}/print/?pdf=1",
        f"/consultation/{visit.pk}/",
        f"/consultation/{visit.pk}/print/",
        f"/consultation/{visit.pk}/print/?pdf=1",
        f"/examinations/{exam.pk}/",
        f"/examinations/{exam.pk}/edit/",
        f"/examinations/{exam.pk}/print/",
        f"/examinations/{exam.pk}/print/?pdf=1",
        f"/prescriptions/{rx.pk}/",
        f"/prescriptions/{rx.pk}/edit/",
        f"/prescriptions/{rx.pk}/print/",
        f"/prescriptions/{rx.pk}/print/?pdf=1",
        f"/optical/orders/{order.pk}/",
        f"/optical/orders/{order.pk}/print/",
        f"/optical/orders/{order.pk}/print/?pdf=1",
        f"/inventory/{product.pk}/",
        f"/suppliers/{supplier.pk}/",
        f"/suppliers/purchases/{po.pk}/",
        f"/billing/invoices/{invoice.pk}/",
        f"/billing/invoices/{invoice.pk}/print/",
        f"/billing/invoices/{invoice.pk}/print/?pdf=1",
        f"/billing/payments/{payment.pk}/print/",
        f"/billing/payments/{payment.pk}/print/?pdf=1",
        f"/cash-register/{cash_day.pk}/print/",
        f"/cash-register/{cash_day.pk}/print/?pdf=1",
        f"/staff/doctors/{doctor.pk}/",
    ]

    for url in detail_and_print_urls:
        resp = client.get(url)
        assert resp.status_code == 200, f"GET {url} returned {resp.status_code}"
        if "pdf=1" in url:
            assert resp["Content-Type"] == "application/pdf"
            assert resp.content.startswith(b"%PDF")


def test_all_rest_api_endpoints_and_jwt(seeded_env):
    api = APIClient()

    # JWT login + /auth/me/
    login_resp = api.post(
        "/api/v1/auth/login/",
        {"username": "admin", "password": "VisionCare@2026"},
        format="json",
    )
    assert login_resp.status_code == 200
    token = login_resp.data["data"]["access"]
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    me_resp = api.get("/api/v1/auth/me/")
    assert me_resp.status_code == 200
    assert me_resp.data["data"]["user"]["username"] == "admin"

    patient = Patient.objects.first()
    doctor = Doctor.objects.first()
    product = Product.objects.first()
    supplier = Supplier.objects.first()
    rx = Prescription.objects.first()
    order = OpticalOrder.objects.first()
    invoice = Invoice.objects.first()
    payment = Payment.objects.first()
    fu = FollowUp.objects.first()

    get_endpoints = [
        "/api/v1/settings/",
        "/api/v1/users/",
        "/api/v1/roles/",
        "/api/v1/access-logs/",
        "/api/v1/audit-logs/",
        "/api/v1/branches/",
        "/api/v1/doctors/",
        "/api/v1/staff/",
        "/api/v1/patients/",
        "/api/v1/patients/search/?q=a",
        f"/api/v1/patients/{patient.pk}/visits/",
        f"/api/v1/patients/{patient.pk}/examinations/",
        f"/api/v1/patients/{patient.pk}/examinations/latest/",
        f"/api/v1/patients/{patient.pk}/prescriptions/",
        f"/api/v1/patients/{patient.pk}/invoices/",
        f"/api/v1/patients/{patient.pk}/optical-orders/",
        f"/api/v1/patients/{patient.pk}/ledger/",
        f"/api/v1/patients/{patient.pk}/medical-history/",
        "/api/v1/appointments/",
        f"/api/v1/appointments/availability/?doctor={doctor.pk}&date={timezone.localdate().isoformat()}",
        "/api/v1/appointments/calendar/",
        "/api/v1/queue/",
        "/api/v1/visits/",
        "/api/v1/examinations/",
        "/api/v1/diagnoses/",
        "/api/v1/prescriptions/",
        f"/api/v1/prescriptions/{rx.pk}/pdf/",
        "/api/v1/medicines/",
        "/api/v1/followups/",
        "/api/v1/products/",
        "/api/v1/products/low-stock/",
        f"/api/v1/products/by-barcode/{product.barcode}/",
        "/api/v1/stock/movements/",
        "/api/v1/stock/valuation/",
        "/api/v1/stock/expiring/?days=365",
        "/api/v1/optical-orders/",
        f"/api/v1/optical-orders/{order.pk}/receipt/",
        "/api/v1/suppliers/",
        f"/api/v1/suppliers/{supplier.pk}/ledger/",
        "/api/v1/purchase-orders/",
        "/api/v1/invoices/",
        f"/api/v1/invoices/{invoice.pk}/pdf/",
        "/api/v1/payments/",
        f"/api/v1/payments/{payment.pk}/receipt/",
        "/api/v1/expenses/",
        "/api/v1/expenses/summary/",
        "/api/v1/expenses/export/?format=csv",
        "/api/v1/expenses/export/?format=xlsx",
        "/api/v1/cash-register/today/",
        "/api/v1/notifications/",
        "/api/v1/reports/patients/?format=csv",
        "/api/v1/reports/appointments/?format=xlsx",
        "/api/v1/reports/revenue/?format=pdf",
        "/api/v1/reports/optical/?format=csv",
        "/api/v1/reports/expenses/?format=csv",
        "/api/v1/reports/profit-loss/?format=pdf",
        "/api/v1/internal/cron/daily/",
    ]
    for url in get_endpoints:
        resp = api.get(url)
        assert resp.status_code == 200, f"API GET {url} returned {resp.status_code}"

    # Interactive POST actions
    assert api.post(f"/api/v1/followups/{fu.pk}/contacted/", {"notes": "Called patient"}, format="json").status_code == 200
    assert api.post(f"/api/v1/prescriptions/{rx.pk}/send-to-optical/", {}, format="json").status_code == 200
    assert api.post("/api/v1/notifications/read-all/", {}, format="json").status_code == 200


def test_role_matrix_enforcement_across_all_5_roles(seeded_env):
    api = APIClient()

    # Doctor: can view queue & visits, cannot access settings or expenses
    api.force_authenticate(user=seeded_env["doctor"])
    assert api.get("/api/v1/queue/").status_code == 200
    assert api.get("/api/v1/visits/").status_code == 200
    assert api.get("/api/v1/settings/").status_code == 403
    assert api.get("/api/v1/expenses/").status_code == 403

    # Receptionist: can view patients & appointments, cannot view prescriptions or cash register
    api.force_authenticate(user=seeded_env["reception"])
    assert api.get("/api/v1/patients/").status_code == 200
    assert api.get("/api/v1/appointments/").status_code == 200
    assert api.get("/api/v1/prescriptions/").status_code == 403
    assert api.get("/api/v1/cash-register/today/").status_code == 403

    # Optician: can view optical & inventory, cannot view consultations or expenses
    api.force_authenticate(user=seeded_env["optician"])
    assert api.get("/api/v1/optical-orders/").status_code == 200
    assert api.get("/api/v1/products/").status_code == 200
    assert api.get("/api/v1/visits/").status_code == 403
    assert api.get("/api/v1/expenses/").status_code == 403

    # Accountant: can view billing, expenses, cash-register, reports; cannot edit examinations
    api.force_authenticate(user=seeded_env["accountant"])
    assert api.get("/api/v1/invoices/").status_code == 200
    assert api.get("/api/v1/expenses/").status_code == 200
    assert api.get("/api/v1/cash-register/today/").status_code == 200
    assert api.get("/api/v1/reports/profit-loss/").status_code == 200
    assert api.get("/api/v1/examinations/").status_code == 403
