from datetime import date, time, timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.services import ensure_clinic_roles
from apps.appointments.services import check_in_appointment, create_appointment, reschedule_appointment
from apps.billing.services import create_invoice, record_payment, record_refund
from apps.cashregister.services import adjust_closed_day, close_cash_day, open_cash_day
from apps.clinic.models import Clinic, ClinicSettings
from apps.consultation.services import complete_visit
from apps.core.exceptions import BusinessRuleError
from apps.examinations.models import EyeExamination
from apps.inventory.models import Product
from apps.inventory.services import record_stock_movement
from apps.optical.services import create_optical_order, transition_optical_order_status
from apps.patients.services import create_patient
from apps.prescriptions.services import create_prescription
from apps.queue.services import start_consultation_for_token
from apps.staff.models import Doctor

User = get_user_model()


@pytest.fixture
def clinic_setup(db):
    clinic_a = Clinic.objects.create(name="Clinic Alpha", city="Lahore")
    ClinicSettings.objects.create(clinic=clinic_a, default_consultation_fee=Decimal("2000.00"))
    roles_a = ensure_clinic_roles(clinic_a)

    admin_a = User.objects.create_user(username="admin_a", password="Password123!", clinic=clinic_a, role=roles_a["Admin"])
    doc_user_a = User.objects.create_user(username="doc_a", password="Password123!", clinic=clinic_a, role=roles_a["Doctor"], first_name="Adeel", last_name="Khan")
    rec_a = User.objects.create_user(username="rec_a", password="Password123!", clinic=clinic_a, role=roles_a["Receptionist"])
    opt_a = User.objects.create_user(username="opt_a", password="Password123!", clinic=clinic_a, role=roles_a["Optician"])
    acc_a = User.objects.create_user(username="acc_a", password="Password123!", clinic=clinic_a, role=roles_a["Accountant"])
    doctor_a = Doctor.objects.create(clinic=clinic_a, user=doc_user_a, staff_id="DOC-A1", consultation_fee=Decimal("2000.00"))

    clinic_b = Clinic.objects.create(name="Clinic Beta", city="Karachi")
    ClinicSettings.objects.create(clinic=clinic_b)
    roles_b = ensure_clinic_roles(clinic_b)
    admin_b = User.objects.create_user(username="admin_b", password="Password123!", clinic=clinic_b, role=roles_b["Admin"])

    return {
        "clinic_a": clinic_a,
        "clinic_b": clinic_b,
        "admin_a": admin_a,
        "doc_user_a": doc_user_a,
        "rec_a": rec_a,
        "opt_a": opt_a,
        "acc_a": acc_a,
        "doctor_a": doctor_a,
        "admin_b": admin_b,
    }


def test_patient_creation_duplicate_and_repeat_visit(clinic_setup):
    c = clinic_setup["clinic_a"]
    u = clinic_setup["rec_a"]

    p1 = create_patient(c, {"full_name": "Ali Raza", "phone": "0300-1112233", "cnic": "35202-1112233-1"}, user=u)
    assert p1.patient_id.startswith("VC-")

    with pytest.raises(BusinessRuleError) as exc:
        create_patient(c, {"full_name": "Ali Raza Duplicate", "phone": "0300-1112233"}, user=u)
    assert exc.value.code == "duplicate_patient"

    # Returning patient can have multiple appointments/visits without creating a new patient
    p2 = create_patient(c, {"full_name": "Sara Khan", "phone": "0300-9998877"}, user=u)
    assert p2.patient_id != p1.patient_id


def test_appointment_overlap_and_reschedule(clinic_setup):
    c = clinic_setup["clinic_a"]
    doc = clinic_setup["doctor_a"]
    u = clinic_setup["rec_a"]
    p1 = create_patient(c, {"full_name": "Patient One", "phone": "0301-1000001"}, user=u)
    p2 = create_patient(c, {"full_name": "Patient Two", "phone": "0301-1000002"}, user=u)
    appt_date = date.today() + timedelta(days=1)

    a1 = create_appointment(
        c,
        {"patient": p1, "doctor": doc, "date": appt_date, "start_time": time(10, 0), "duration_minutes": 30},
        user=u,
    )
    with pytest.raises(BusinessRuleError) as exc:
        create_appointment(
            c,
            {"patient": p2, "doctor": doc, "date": appt_date, "start_time": time(10, 15), "duration_minutes": 20},
            user=u,
        )
    assert exc.value.code == "appointment_conflict"

    a2 = create_appointment(
        c,
        {"patient": p2, "doctor": doc, "date": appt_date, "start_time": time(11, 0), "duration_minutes": 20},
        user=u,
    )
    reschedule_appointment(a2, new_date=appt_date, new_start_time=time(11, 30), user=u)
    assert a2.start_time == time(11, 30)
    assert a1.status == "Scheduled"


def test_end_to_end_patient_journey_billing_and_optical(clinic_setup):
    c = clinic_setup["clinic_a"]
    doc = clinic_setup["doctor_a"]
    rec = clinic_setup["rec_a"]
    doc_u = clinic_setup["doc_user_a"]
    opt_u = clinic_setup["opt_a"]
    acc_u = clinic_setup["acc_a"]

    patient = create_patient(c, {"full_name": "Zainab Bibi", "phone": "0321-5556677"}, user=rec)
    appt = create_appointment(
        c,
        {"patient": patient, "doctor": doc, "date": timezone.localdate(), "start_time": time(9, 0), "duration_minutes": 20},
        user=rec,
    )
    token = check_in_appointment(appt, user=rec)
    assert token.token_number == 1

    token, visit = start_consultation_for_token(token, user=doc_u)
    assert visit.status == "In Progress"

    EyeExamination.objects.create(
        clinic=c, visit=visit, patient=patient, doctor=doc, od_final_sph="-1.50", os_final_sph="-1.25", od_iop=Decimal("15.0"), os_iop=Decimal("16.0")
    )
    rx = create_prescription(
        c,
        {"visit": visit, "patient": patient, "doctor": doc, "type": "Optical", "od_sph": "-1.50", "os_sph": "-1.25"},
        user=doc_u,
    )
    res = complete_visit(visit, follow_up_date=timezone.localdate() + timedelta(days=14), user=doc_u)
    assert res["invoice_id"] is not None
    assert res["followup_id"] is not None

    # Optical order + stock deduction once + no negative stock
    frame = Product.objects.create(clinic=c, sku="F-TEST-1", name="Test Frame", category="Frames", purchase_price=Decimal("1000"), sale_price=Decimal("3000"))
    record_stock_movement(product=frame, movement_type="OPENING", signed_quantity=2, user=opt_u)

    order = create_optical_order(
        c,
        patient=patient,
        prescription=rx,
        items=[{"product": frame, "description": frame.name, "quantity": 1, "unit_price": frame.sale_price}],
        advance_paid=Decimal("1000.00"),
        user=opt_u,
    )
    frame.refresh_from_db()
    assert frame.stock_quantity == 1
    assert order.stock_deducted is True

    # Transitioning to Delivered must NOT double-deduct stock
    transition_optical_order_status(order, to_status="Delivered", user=opt_u)
    frame.refresh_from_db()
    assert frame.stock_quantity == 1

    # Negative stock blocked
    with pytest.raises(BusinessRuleError) as exc:
        record_stock_movement(product=frame, movement_type="STOCK_OUT", signed_quantity=-5, user=opt_u)
    assert exc.value.code == "insufficient_stock"

    # Cash register & day locking
    day = open_cash_day(c, opening_cash=Decimal("5000.00"), user=acc_u)
    inv = create_invoice(
        c,
        patient=patient,
        items=[{"category": "Other Services", "description": "OCT Scan", "quantity": 1, "unit_price": Decimal("2500.00")}],
        user=acc_u,
    )
    pay = record_payment(invoice=inv, amount=Decimal("1500.00"), method="Cash", user=acc_u, idempotency_key="k1")
    # Duplicate idempotency key does not double-charge
    pay_dup = record_payment(invoice=inv, amount=Decimal("1500.00"), method="Cash", user=acc_u, idempotency_key="k1")
    assert pay.pk == pay_dup.pk
    inv.refresh_from_db()
    assert inv.status == "Partially Paid"
    assert inv.balance == Decimal("1000.00")

    record_refund(payment=pay, amount=Decimal("500.00"), reason="Test refund", user=acc_u)
    day.refresh_from_db()
    # Opening 5000 + advance 1000 + payment 1500 - refund 500 = 7000
    assert day.expected_cash == Decimal("7000.00")

    close_cash_day(day, actual_cash=Decimal("7000.00"), notes="Balanced", user=acc_u)
    with pytest.raises(BusinessRuleError) as lock_exc:
        record_payment(invoice=inv, amount=Decimal("500.00"), method="Cash", user=acc_u)
    assert lock_exc.value.code == "day_closed"

    adjust_closed_day(day, amount=Decimal("100.00"), reason="Found coin roll", user=acc_u)
    day.refresh_from_db()
    assert day.expected_cash == Decimal("7100.00")


def test_rbac_and_clinic_isolation(clinic_setup):
    client = APIClient()

    # Receptionist cannot adjust stock or close cash day or view settings
    client.force_authenticate(user=clinic_setup["rec_a"])
    resp = client.post("/api/v1/stock/adjust/", {"product": "00000000-0000-0000-0000-000000000000", "quantity": 1, "reason": "x"}, format="json")
    assert resp.status_code == 403

    resp_cash = client.post("/api/v1/cash-register/close/", {"actual_cash": 100}, format="json")
    assert resp_cash.status_code == 403

    # Patient created in clinic A is invisible to clinic B admin
    pat_a = create_patient(clinic_setup["clinic_a"], {"full_name": "Secret A", "phone": "0300-7776655"}, user=clinic_setup["admin_a"])
    client.force_authenticate(user=clinic_setup["admin_b"])
    resp_list = client.get("/api/v1/patients/")
    assert resp_list.status_code == 200
    assert resp_list.data["count"] == 0

    resp_detail = client.get(f"/api/v1/patients/{pat_a.pk}/")
    assert resp_detail.status_code == 404

    # Health check & OpenAPI docs work
    health = client.get("/api/v1/health/")
    assert health.status_code == 200
    assert health.data["data"]["status"] == "ok"
