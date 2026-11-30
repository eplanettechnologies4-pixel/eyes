from decimal import Decimal
from django.db import transaction
from django.utils import timezone

from apps.clinic.services import generate_formatted_number, get_clinic_settings
from apps.core.audit import log_audit
from apps.core.exceptions import BusinessRuleError
from apps.inventory.services import record_stock_movement
from .models import OpticalOrder, OpticalOrderItem, OrderStatusHistory


def _deduct_order_stock(order: OpticalOrder, *, user=None):
    locked_order = OpticalOrder.objects.select_for_update().get(pk=order.pk)
    if locked_order.stock_deducted:
        return
    for item in locked_order.items.select_related("product").all():
        if item.product_id:
            record_stock_movement(
                product=item.product,
                movement_type="SALE",
                signed_quantity=-int(item.quantity),
                reference_type="OpticalOrder",
                reference_id=str(locked_order.pk),
                reason=f"Optical order {locked_order.order_number}",
                user=user,
            )
    locked_order.stock_deducted = True
    locked_order.save(update_fields=["stock_deducted", "updated_at"])
    order.stock_deducted = True


@transaction.atomic
def create_optical_order(
    clinic,
    *,
    patient,
    items: list[dict],
    prescription=None,
    doctor=None,
    discount=Decimal("0.00"),
    advance_paid=Decimal("0.00"),
    payment_method="Cash",
    expected_delivery=None,
    lens_specifications=None,
    notes="",
    user=None,
) -> OpticalOrder:
    from apps.billing.services import create_invoice, record_payment

    if not items:
        raise BusinessRuleError("At least one frame, lens, or item is required.")

    order_number = generate_formatted_number(clinic, "order", "OPT", pad=5)
    disc = Decimal(str(discount or 0))
    adv = Decimal(str(advance_paid or 0))

    order = OpticalOrder.objects.create(
        clinic=clinic,
        order_number=order_number,
        patient=patient,
        prescription=prescription,
        doctor=doctor or (prescription.doctor if prescription else None),
        expected_delivery=expected_delivery,
        status="New",
        discount=disc,
        advance_paid=adv,
        lens_specifications=lens_specifications or {},
        notes=notes,
        created_by=user,
        updated_by=user,
    )

    subtotal = Decimal("0.00")
    invoice_items = []
    for item in items:
        prod = item.get("product")
        qty = int(item.get("quantity") or 1)
        unit_price = Decimal(str(item.get("unit_price") if item.get("unit_price") is not None else (prod.sale_price if prod else 0)))
        line_disc = Decimal(str(item.get("discount") or 0))
        desc = item.get("description") or (prod.name if prod else "Optical Item")
        oi = OpticalOrderItem.objects.create(
            clinic=clinic,
            order=order,
            product=prod,
            description=desc,
            quantity=qty,
            unit_price=unit_price,
            discount=line_disc,
            created_by=user,
            updated_by=user,
        )
        subtotal += oi.line_total
        invoice_items.append(
            {
                "category": "Optical Products",
                "description": desc,
                "product": prod,
                "quantity": qty,
                "unit_price": unit_price,
                "discount": line_disc,
            }
        )

    if disc > subtotal:
        raise BusinessRuleError("Order discount cannot exceed subtotal.")

    order.subtotal = subtotal
    order.total = max(Decimal("0.00"), subtotal - disc)
    if adv > order.total:
        raise BusinessRuleError("Advance payment cannot exceed total order amount.")
    order.balance = order.total - adv
    order.save(update_fields=["subtotal", "total", "balance", "updated_at"])

    OrderStatusHistory.objects.create(
        clinic=clinic,
        order=order,
        from_status="",
        to_status="New",
        changed_by=user if getattr(user, "is_authenticated", False) else None,
        note="Order created",
    )

    invoice = create_invoice(
        clinic=clinic,
        patient=patient,
        doctor=order.doctor,
        items=invoice_items,
        discount_amount=disc,
        notes=f"Optical Order {order.order_number}",
        user=user,
    )
    order.invoice = invoice
    order.save(update_fields=["invoice", "updated_at"])

    if adv > 0:
        record_payment(invoice=invoice, amount=adv, method=payment_method, user=user)

    settings_obj = get_clinic_settings(clinic)
    if settings_obj.stock_deduct_on == "CONFIRMED":
        _deduct_order_stock(order, user=user)

    log_audit(action="create", model="OpticalOrder", object_id=str(order.pk), user=user, clinic=clinic)
    return order


@transaction.atomic
def create_optical_order_from_prescription(rx, *, user=None) -> OpticalOrder:
    items = [
        {
            "product": None,
            "description": f"Prescription Lenses ({rx.lens_type or 'Distance'}) - {rx.lens_recommendation or 'Standard'}",
            "quantity": 1,
            "unit_price": Decimal("3500.00"),
        }
    ]
    return create_optical_order(
        rx.clinic,
        patient=rx.patient,
        prescription=rx,
        doctor=rx.doctor,
        items=items,
        lens_specifications={
            "type": rx.lens_type,
            "od_sph": rx.od_sph,
            "od_cyl": rx.od_cyl,
            "od_axis": rx.od_axis,
            "od_add": rx.od_add,
            "os_sph": rx.os_sph,
            "os_cyl": rx.os_cyl,
            "os_axis": rx.os_axis,
            "os_add": rx.os_add,
            "pd_distance": rx.pd_distance,
            "pd_near": rx.pd_near,
        },
        notes=f"Created from Prescription {rx.prescription_number}",
        user=user,
    )


@transaction.atomic
def transition_optical_order_status(order: OpticalOrder, *, to_status: str, note: str = "", user=None) -> OpticalOrder:
    from apps.notifications.services import notify_role

    prev = order.status
    if prev == to_status:
        return order

    order.status = to_status
    if to_status == "Delivered":
        order.delivered_at = timezone.now()
        settings_obj = get_clinic_settings(order.clinic)
        if settings_obj.stock_deduct_on == "DELIVERED":
            _deduct_order_stock(order, user=user)

    order.updated_by = user
    order.save(update_fields=["status", "delivered_at", "updated_by", "updated_at"])

    OrderStatusHistory.objects.create(
        clinic=order.clinic,
        order=order,
        from_status=prev,
        to_status=to_status,
        changed_by=user if getattr(user, "is_authenticated", False) else None,
        note=note,
    )

    if to_status == "Ready":
        notify_role(
            clinic=order.clinic,
            role_name="Receptionist",
            notif_type="glasses_ready",
            title=f"Glasses ready: {order.patient.full_name}",
            message=f"Optical order {order.order_number} is ready for delivery.",
            link_url=f"/optical/orders/{order.pk}/",
        )

    log_audit(
        action="status_change",
        model="OpticalOrder",
        object_id=str(order.pk),
        before={"status": prev},
        after={"status": to_status},
        user=user,
        clinic=order.clinic,
    )
    return order


@transaction.atomic
def add_optical_payment(order: OpticalOrder, *, amount: Decimal, method: str = "Cash", reference: str = "", user=None):
    from apps.billing.services import record_payment

    amt = Decimal(str(amount))
    if not order.invoice:
        raise BusinessRuleError("Order has no linked invoice.")
    payment = record_payment(invoice=order.invoice, amount=amt, method=method, reference_no=reference, user=user)
    order.advance_paid += amt
    order.balance = max(Decimal("0.00"), order.total - order.advance_paid)
    order.save(update_fields=["advance_paid", "balance", "updated_at"])
    return payment
