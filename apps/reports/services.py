from datetime import date, timedelta
from decimal import Decimal
from django.db.models import Count, F, Sum
from django.db.models.functions import TruncDate, TruncMonth
from django.utils import timezone

from apps.appointments.models import Appointment
from apps.billing.models import Invoice, InvoiceItem, Payment, Refund
from apps.consultation.models import Visit
from apps.expenses.models import Expense
from apps.inventory.models import Product
from apps.optical.models import OpticalOrder
from apps.patients.models import Patient
from apps.prescriptions.models import Prescription
from apps.queue.models import QueueToken
from apps.staff.models import Doctor


def parse_date_range(params) -> tuple[date, date]:
    today = timezone.localdate()
    preset = params.get("preset")
    if preset == "today":
        return today, today
    if preset == "yesterday":
        y = today - timedelta(days=1)
        return y, y
    if preset == "7d":
        return today - timedelta(days=6), today
    if preset == "last_month":
        first_this = today.replace(day=1)
        last_prev = first_this - timedelta(days=1)
        return last_prev.replace(day=1), last_prev
    if preset == "this_month":
        return today.replace(day=1), today

    start_raw = params.get("start")
    end_raw = params.get("end")
    start = date.fromisoformat(start_raw[:10]) if start_raw else today.replace(day=1)
    end = date.fromisoformat(end_raw[:10]) if end_raw else today
    return start, end


def get_dashboard_summary(clinic) -> dict:
    today = timezone.localdate()
    yesterday = today - timedelta(days=1)
    month_start = today.replace(day=1)

    total_patients = Patient.objects.for_clinic(clinic).count()
    new_patients_month = Patient.objects.for_clinic(clinic).filter(registration_date__gte=month_start).count()

    today_appts = Appointment.objects.for_clinic(clinic).filter(date=today).exclude(status="Cancelled").count()
    yesterday_appts = Appointment.objects.for_clinic(clinic).filter(date=yesterday).exclude(status="Cancelled").count()

    today_rev = Payment.objects.for_clinic(clinic).filter(paid_at__date=today).aggregate(t=Sum("amount"))["t"] or Decimal("0.00")
    yesterday_rev = Payment.objects.for_clinic(clinic).filter(paid_at__date=yesterday).aggregate(t=Sum("amount"))["t"] or Decimal("0.00")

    waiting_patients = QueueToken.objects.for_clinic(clinic).filter(date=today, status__in=["Waiting", "Called"]).count()
    completed_consults = Visit.objects.for_clinic(clinic).filter(visit_date=today, status="Completed").count()
    yesterday_consults = Visit.objects.for_clinic(clinic).filter(visit_date=yesterday, status="Completed").count()

    unpaid_invoices = Invoice.objects.for_clinic(clinic).filter(status__in=["Unpaid", "Partially Paid"])
    outstanding_amount = sum((inv.balance for inv in unpaid_invoices), Decimal("0.00"))

    def pct_delta(curr, prev):
        c = float(curr or 0)
        p = float(prev or 0)
        if p == 0:
            return 100.0 if c > 0 else 0.0
        return round(((c - p) / p) * 100.0, 1)

    return {
        "total_patients": total_patients,
        "new_patients_month": new_patients_month,
        "today_appointments": today_appts,
        "appointments_delta": pct_delta(today_appts, yesterday_appts),
        "today_revenue": str(today_rev),
        "revenue_delta": pct_delta(today_rev, yesterday_rev),
        "waiting_patients": waiting_patients,
        "completed_consultations": completed_consults,
        "consultations_delta": pct_delta(completed_consults, yesterday_consults),
        "outstanding_payments": str(outstanding_amount),
        "outstanding_count": unpaid_invoices.count(),
    }


def get_revenue_series(clinic, range_type: str = "daily") -> dict:
    today = timezone.localdate()
    if range_type == "monthly":
        start = (today.replace(day=1) - timedelta(days=330)).replace(day=1)
        qs = (
            Payment.objects.for_clinic(clinic)
            .filter(paid_at__date__gte=start)
            .annotate(period=TruncMonth("paid_at"))
            .values("period")
            .annotate(total=Sum("amount"))
            .order_by("period")
        )
        labels = [row["period"].strftime("%b %Y") for row in qs]
        values = [float(row["total"] or 0) for row in qs]
    else:
        days = 7 if range_type == "weekly" else 14
        start = today - timedelta(days=days - 1)
        raw = {
            row["period"]: float(row["total"] or 0)
            for row in Payment.objects.for_clinic(clinic)
            .filter(paid_at__date__gte=start)
            .annotate(period=TruncDate("paid_at"))
            .values("period")
            .annotate(total=Sum("amount"))
        }
        labels = []
        values = []
        for i in range(days):
            d = start + timedelta(days=i)
            labels.append(d.strftime("%d %b"))
            values.append(raw.get(d, 0.0))

    return {"labels": labels, "values": values}


def get_patient_flow(clinic) -> dict:
    today = timezone.localdate()
    tokens = QueueToken.objects.for_clinic(clinic).filter(date=today)
    return {
        "registered": Patient.objects.for_clinic(clinic).filter(registration_date=today).count(),
        "checked_in": tokens.count(),
        "waiting": tokens.filter(status__in=["Waiting", "Called"]).count(),
        "in_consultation": tokens.filter(status="In Consultation").count(),
        "completed": tokens.filter(status="Completed").count(),
    }


def get_doctor_cards(clinic) -> list[dict]:
    today = timezone.localdate()
    cards = []
    for doc in Doctor.objects.for_clinic(clinic).select_related("user"):
        appts = Appointment.objects.for_clinic(clinic).filter(doctor=doc, date=today).exclude(status="Cancelled")
        cards.append(
            {
                "id": str(doc.pk),
                "name": doc.full_name,
                "specialization": doc.specialization,
                "today_appointments": appts.count(),
                "completed": appts.filter(status="Completed").count(),
                "is_available": doc.is_available,
            }
        )
    return cards


def get_recent_activity(clinic) -> list[dict]:
    events = []
    for p in Patient.objects.for_clinic(clinic).order_by("-created_at")[:4]:
        events.append({"type": "Patient", "title": f"Registered {p.full_name} ({p.patient_id})", "time": p.created_at.isoformat(), "url": f"/patients/{p.pk}/"})
    for v in Visit.objects.for_clinic(clinic).select_related("patient").order_by("-created_at")[:4]:
        events.append({"type": "Consultation", "title": f"{v.visit_number} - {v.patient.full_name} ({v.status})", "time": v.created_at.isoformat(), "url": f"/consultation/{v.pk}/"})
    for rx in Prescription.objects.for_clinic(clinic).select_related("patient").order_by("-created_at")[:4]:
        events.append({"type": "Prescription", "title": f"{rx.prescription_number} - {rx.patient.full_name}", "time": rx.created_at.isoformat(), "url": f"/prescriptions/{rx.pk}/"})
    for o in OpticalOrder.objects.for_clinic(clinic).select_related("patient").order_by("-created_at")[:4]:
        events.append({"type": "Optical", "title": f"{o.order_number} - {o.patient.full_name} ({o.status})", "time": o.created_at.isoformat(), "url": f"/optical/orders/{o.pk}/"})
    events.sort(key=lambda e: e["time"], reverse=True)
    return events[:10]
