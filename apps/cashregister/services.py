from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.core.audit import log_audit
from apps.core.exceptions import BusinessRuleError
from .models import CashAdjustment, CashDeposit, CashRegisterDay


def ensure_day_not_closed(clinic, target_date):
    day = CashRegisterDay.objects.filter(clinic=clinic, date=target_date, is_deleted=False).first()
    if day and day.status == "Closed":
        raise BusinessRuleError(
            f"Cash register for {target_date} is closed and locked. Use an authorized Cash Adjustment instead.",
            code="day_closed",
        )
    return day


def recompute_day_totals(day: CashRegisterDay) -> CashRegisterDay:
    from apps.billing.models import Payment, Refund
    from apps.expenses.models import Expense

    target_date = day.date
    payments = Payment.objects.filter(clinic=day.clinic, paid_at__date=target_date, is_deleted=False)
    cash_in = payments.filter(method="Cash").aggregate(t=Sum("amount"))["t"] or Decimal("0.00")
    card_in = payments.filter(method="Card").aggregate(t=Sum("amount"))["t"] or Decimal("0.00")
    digital_in = payments.filter(method__in=["Bank Transfer", "JazzCash", "Easypaisa", "Other"]).aggregate(t=Sum("amount"))["t"] or Decimal("0.00")

    cash_expenses = Expense.objects.filter(
        clinic=day.clinic, date=target_date, payment_method="Cash", is_deleted=False
    ).aggregate(t=Sum("amount"))["t"] or Decimal("0.00")

    cash_refunds = Refund.objects.filter(
        clinic=day.clinic, refunded_at__date=target_date, method="Cash", is_deleted=False
    ).aggregate(t=Sum("amount"))["t"] or Decimal("0.00")

    deposits = day.deposits.filter(is_deleted=False).aggregate(t=Sum("amount"))["t"] or Decimal("0.00")
    adjustments = day.adjustments.filter(is_deleted=False).aggregate(t=Sum("amount"))["t"] or Decimal("0.00")

    day.total_cash_received = cash_in
    day.total_card = card_in
    day.total_digital = digital_in
    day.total_expenses = cash_expenses
    day.total_refunds = cash_refunds
    day.total_deposits = deposits
    day.expected_cash = day.opening_cash + cash_in - cash_expenses - cash_refunds - deposits + adjustments
    if day.actual_cash is not None:
        day.discrepancy = day.actual_cash - day.expected_cash
    day.save(
        update_fields=[
            "total_cash_received",
            "total_card",
            "total_digital",
            "total_expenses",
            "total_refunds",
            "total_deposits",
            "expected_cash",
            "discrepancy",
            "updated_at",
        ]
    )
    return day


@transaction.atomic
def open_cash_day(clinic, *, opening_cash: Decimal, target_date=None, user=None) -> CashRegisterDay:
    target_date = target_date or timezone.localdate()
    day = CashRegisterDay.objects.filter(clinic=clinic, date=target_date, is_deleted=False).first()
    if day:
        if day.status == "Closed":
            raise BusinessRuleError(f"Day {target_date} is already closed.")
        return recompute_day_totals(day)

    day = CashRegisterDay.objects.create(
        clinic=clinic,
        date=target_date,
        opening_cash=Decimal(str(opening_cash or 0)),
        status="Open",
        opened_by=user,
        created_by=user,
        updated_by=user,
    )
    recompute_day_totals(day)
    log_audit(action="open_day", model="CashRegisterDay", object_id=str(day.pk), user=user, clinic=clinic)
    return day


@transaction.atomic
def record_cash_deposit(day: CashRegisterDay, *, amount: Decimal, bank: str, reference: str = "", user=None) -> CashDeposit:
    if day.status == "Closed":
        raise BusinessRuleError("Cannot record deposit on a closed cash register day.")
    amt = Decimal(str(amount))
    if amt <= 0:
        raise BusinessRuleError("Deposit amount must be positive.")
    dep = CashDeposit.objects.create(
        clinic=day.clinic,
        day=day,
        amount=amt,
        bank=bank,
        reference=reference,
        created_by=user,
        updated_by=user,
    )
    recompute_day_totals(day)
    return dep


@transaction.atomic
def close_cash_day(day: CashRegisterDay, *, actual_cash: Decimal, notes: str = "", user=None) -> CashRegisterDay:
    locked = CashRegisterDay.objects.select_for_update().get(pk=day.pk)
    if locked.status == "Closed":
        raise BusinessRuleError("This day is already closed.")
    recompute_day_totals(locked)
    actual = Decimal(str(actual_cash))
    diff = actual - locked.expected_cash
    if diff != Decimal("0.00") and not notes.strip():
        raise BusinessRuleError(
            f"Cash discrepancy of PKR {diff} detected. A closing note is required.",
            fields={"notes": ["Please explain the cash discrepancy before closing."]},
        )
    locked.actual_cash = actual
    locked.discrepancy = diff
    locked.status = "Closed"
    locked.closed_by = user
    locked.closed_at = timezone.now()
    locked.notes = notes
    locked.updated_by = user
    locked.save()
    log_audit(
        action="close_day",
        model="CashRegisterDay",
        object_id=str(locked.pk),
        after={"expected": str(locked.expected_cash), "actual": str(actual), "discrepancy": str(diff)},
        user=user,
        clinic=locked.clinic,
    )
    return locked


@transaction.atomic
def adjust_closed_day(day: CashRegisterDay, *, amount: Decimal, reason: str, user=None) -> CashAdjustment:
    if not reason.strip():
        raise BusinessRuleError("Reason is required for a cash adjustment.", fields={"reason": ["Required."]})
    adj = CashAdjustment.objects.create(
        clinic=day.clinic,
        day=day,
        amount=Decimal(str(amount)),
        reason=reason.strip(),
        approved_by=user,
        created_by=user,
        updated_by=user,
    )
    recompute_day_totals(day)
    log_audit(
        action="cash_adjustment",
        model="CashRegisterDay",
        object_id=str(day.pk),
        after={"amount": str(adj.amount), "reason": adj.reason},
        user=user,
        clinic=day.clinic,
    )
    return adj
