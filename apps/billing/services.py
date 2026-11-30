from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.cashregister.services import ensure_day_not_closed, recompute_day_totals
from apps.clinic.services import generate_formatted_number, get_clinic_settings
from apps.core.audit import log_audit
from apps.core.exceptions import BusinessRuleError
from .models import Invoice, InvoiceItem, Payment, Refund


def recompute_invoice_totals_and_status(invoice: Invoice) -> Invoice:
    items = list(invoice.items.filter(is_deleted=False))
    subtotal = sum((i.line_total for i in items), Decimal("0.00"))
    categories = sorted({i.category for i in items})
    invoice.category_summary = ", ".join(categories)[:255]
    invoice.subtotal = subtotal

    disc_amt = invoice.discount_amount or Decimal("0.00")
    if invoice.discount_percent and invoice.discount_percent > 0 and disc_amt == Decimal("0.00"):
        disc_amt = (subtotal * invoice.discount_percent / Decimal("100.00")).quantize(Decimal("0.01"))
    if disc_amt > subtotal:
        raise BusinessRuleError("Discount cannot exceed invoice subtotal.", fields={"discount_amount": ["Exceeds subtotal."]})
    invoice.discount_amount = disc_amt

    settings_obj = get_clinic_settings(invoice.clinic)
    taxable = max(Decimal("0.00"), subtotal - disc_amt)
    if settings_obj.tax_enabled and settings_obj.default_tax_percent > 0:
        invoice.tax_amount = (taxable * settings_obj.default_tax_percent / Decimal("100.00")).quantize(Decimal("0.01"))
    else:
        invoice.tax_amount = Decimal("0.00")

    invoice.grand_total = taxable + invoice.tax_amount

    if invoice.status not in ("Cancelled", "Refunded"):
        paid = invoice.payments.filter(is_deleted=False).aggregate(t=Sum("amount"))["t"] or Decimal("0.00")
        refunded = invoice.refunds.filter(is_deleted=False).aggregate(t=Sum("amount"))["t"] or Decimal("0.00")
        net_paid = max(Decimal("0.00"), paid - refunded)
        if refunded > 0 and net_paid == Decimal("0.00") and paid > Decimal("0.00"):
            invoice.status = "Refunded"
        elif invoice.grand_total == Decimal("0.00") or net_paid >= invoice.grand_total:
            invoice.status = "Paid"
        elif net_paid > Decimal("0.00"):
            invoice.status = "Partially Paid"
        else:
            invoice.status = "Unpaid"

    invoice.save()
    return invoice


def _validate_discount_permission(clinic, subtotal: Decimal, discount_amount: Decimal, discount_percent: Decimal, user):
    if (discount_amount or 0) <= 0 and (discount_percent or 0) <= 0:
        return
    if user and getattr(user, "is_authenticated", False):
        if not user.has_module_perm("billing", "discount"):
            raise BusinessRuleError("You do not have permission to apply discounts.")
        settings_obj = get_clinic_settings(clinic)
        effective_pct = discount_percent or (
            (discount_amount / subtotal * Decimal("100.00")) if subtotal > 0 else Decimal("0.00")
        )
        if user.role_name != "Admin" and effective_pct > settings_obj.max_discount_percent:
            raise BusinessRuleError(
                f"Discount exceeds your allowed limit of {settings_obj.max_discount_percent}%."
            )


@transaction.atomic
def create_invoice(
    clinic,
    *,
    patient,
    items: list[dict],
    doctor=None,
    visit=None,
    invoice_date=None,
    discount_amount=Decimal("0.00"),
    discount_percent=Decimal("0.00"),
    notes: str = "",
    payments: list[dict] | None = None,
    user=None,
) -> Invoice:
    if not items:
        raise BusinessRuleError("An invoice requires at least one line item.")

    settings_obj = get_clinic_settings(clinic)
    inv_number = generate_formatted_number(clinic, "invoice", settings_obj.invoice_prefix, pad=6)

    disc_amt = Decimal(str(discount_amount or 0))
    disc_pct = Decimal(str(discount_percent or 0))

    invoice = Invoice.objects.create(
        clinic=clinic,
        invoice_number=inv_number,
        patient=patient,
        doctor=doctor,
        visit=visit,
        invoice_date=invoice_date or timezone.localdate(),
        discount_amount=disc_amt,
        discount_percent=disc_pct,
        notes=notes,
        created_by=user if getattr(user, "is_authenticated", False) else None,
        updated_by=user if getattr(user, "is_authenticated", False) else None,
    )

    subtotal_preview = Decimal("0.00")
    for item in items:
        ii = InvoiceItem.objects.create(
            clinic=clinic,
            invoice=invoice,
            category=item.get("category") or "Consultation",
            description=item["description"],
            product=item.get("product"),
            quantity=int(item.get("quantity") or 1),
            unit_price=Decimal(str(item.get("unit_price") or 0)),
            discount=Decimal(str(item.get("discount") or 0)),
            created_by=user if getattr(user, "is_authenticated", False) else None,
            updated_by=user if getattr(user, "is_authenticated", False) else None,
        )
        subtotal_preview += ii.line_total

    _validate_discount_permission(clinic, subtotal_preview, disc_amt, disc_pct, user)
    recompute_invoice_totals_and_status(invoice)

    for pay in payments or []:
        if Decimal(str(pay.get("amount") or 0)) > 0:
            record_payment(
                invoice=invoice,
                amount=Decimal(str(pay["amount"])),
                method=pay.get("method", "Cash"),
                reference_no=pay.get("reference_no", ""),
                idempotency_key=pay.get("idempotency_key", ""),
                user=user,
            )

    log_audit(action="create", model="Invoice", object_id=str(invoice.pk), user=user, clinic=clinic)
    return invoice


@transaction.atomic
def update_invoice_items(invoice: Invoice, *, items: list[dict], discount_amount=None, discount_percent=None, notes=None, user=None) -> Invoice:
    if invoice.status in ("Cancelled", "Refunded"):
        raise BusinessRuleError(f"Cannot edit a {invoice.status.lower()} invoice.")

    invoice.items.all().delete()
    subtotal_preview = Decimal("0.00")
    for item in items:
        ii = InvoiceItem.objects.create(
            clinic=invoice.clinic,
            invoice=invoice,
            category=item.get("category") or "Consultation",
            description=item["description"],
            product=item.get("product"),
            quantity=int(item.get("quantity") or 1),
            unit_price=Decimal(str(item.get("unit_price") or 0)),
            discount=Decimal(str(item.get("discount") or 0)),
            created_by=user,
            updated_by=user,
        )
        subtotal_preview += ii.line_total

    if discount_amount is not None:
        invoice.discount_amount = Decimal(str(discount_amount))
    if discount_percent is not None:
        invoice.discount_percent = Decimal(str(discount_percent))
    if notes is not None:
        invoice.notes = notes

    _validate_discount_permission(invoice.clinic, subtotal_preview, invoice.discount_amount, invoice.discount_percent, user)
    invoice.updated_by = user
    recompute_invoice_totals_and_status(invoice)
    log_audit(action="update", model="Invoice", object_id=str(invoice.pk), user=user, clinic=invoice.clinic)
    return invoice


@transaction.atomic
def record_payment(
    *,
    invoice: Invoice,
    amount: Decimal,
    method: str = "Cash",
    reference_no: str = "",
    paid_at=None,
    idempotency_key: str = "",
    user=None,
) -> Payment:
    locked_inv = Invoice.objects.select_for_update().get(pk=invoice.pk)
    if locked_inv.status == "Cancelled":
        raise BusinessRuleError("Cannot accept payment for a cancelled invoice.")

    if idempotency_key:
        existing = Payment.objects.filter(
            clinic=locked_inv.clinic, invoice=locked_inv, idempotency_key=idempotency_key, is_deleted=False
        ).first()
        if existing:
            return existing

    amt = Decimal(str(amount))
    if amt <= 0:
        raise BusinessRuleError("Payment amount must be greater than zero.")
    if amt > locked_inv.balance:
        raise BusinessRuleError(
            f"Payment PKR {amt} exceeds remaining balance PKR {locked_inv.balance}.",
            fields={"amount": [f"Cannot exceed balance of PKR {locked_inv.balance}."]},
        )

    pay_dt = paid_at or timezone.now()
    cash_day = ensure_day_not_closed(locked_inv.clinic, pay_dt.date() if hasattr(pay_dt, "date") else timezone.localdate())

    settings_obj = get_clinic_settings(locked_inv.clinic)
    receipt_no = generate_formatted_number(locked_inv.clinic, "receipt", settings_obj.receipt_prefix, pad=6)

    payment = Payment.objects.create(
        clinic=locked_inv.clinic,
        receipt_number=receipt_no,
        invoice=locked_inv,
        patient=locked_inv.patient,
        amount=amt,
        method=method,
        reference_no=reference_no,
        paid_at=pay_dt,
        received_by=user if getattr(user, "is_authenticated", False) else None,
        cash_register_day=cash_day,
        idempotency_key=idempotency_key,
        created_by=user if getattr(user, "is_authenticated", False) else None,
        updated_by=user if getattr(user, "is_authenticated", False) else None,
    )
    recompute_invoice_totals_and_status(locked_inv)
    if cash_day:
        recompute_day_totals(cash_day)

    log_audit(
        action="payment",
        model="Payment",
        object_id=str(payment.pk),
        after={"invoice": locked_inv.invoice_number, "amount": str(amt), "method": method},
        user=user,
        clinic=locked_inv.clinic,
    )
    return payment


@transaction.atomic
def record_refund(
    *,
    payment: Payment,
    amount: Decimal,
    reason: str,
    method: str | None = None,
    user=None,
) -> Refund:
    if not reason.strip():
        raise BusinessRuleError("Refund reason is required.", fields={"reason": ["Required."]})

    locked_inv = Invoice.objects.select_for_update().get(pk=payment.invoice_id)
    amt = Decimal(str(amount))
    if amt <= 0:
        raise BusinessRuleError("Refund amount must be positive.")

    already_refunded = payment.refunds.filter(is_deleted=False).aggregate(t=Sum("amount"))["t"] or Decimal("0.00")
    refundable = payment.amount - already_refunded
    if amt > refundable:
        raise BusinessRuleError(f"Cannot refund PKR {amt}; only PKR {refundable} remaining on receipt {payment.receipt_number}.")

    cash_day = ensure_day_not_closed(locked_inv.clinic, timezone.localdate())
    refund = Refund.objects.create(
        clinic=locked_inv.clinic,
        payment=payment,
        invoice=locked_inv,
        amount=amt,
        reason=reason.strip(),
        method=method or payment.method,
        approved_by=user if getattr(user, "is_authenticated", False) else None,
        refunded_by=user if getattr(user, "is_authenticated", False) else None,
        created_by=user if getattr(user, "is_authenticated", False) else None,
        updated_by=user if getattr(user, "is_authenticated", False) else None,
    )
    recompute_invoice_totals_and_status(locked_inv)
    if cash_day:
        recompute_day_totals(cash_day)

    log_audit(
        action="refund",
        model="Refund",
        object_id=str(refund.pk),
        after={"invoice": locked_inv.invoice_number, "amount": str(amt), "reason": reason},
        user=user,
        clinic=locked_inv.clinic,
    )
    return refund
