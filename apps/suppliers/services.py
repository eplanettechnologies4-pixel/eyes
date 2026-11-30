from decimal import Decimal
from django.db import transaction

from apps.clinic.services import generate_formatted_number
from apps.core.audit import log_audit
from apps.core.exceptions import BusinessRuleError
from apps.inventory.services import record_stock_movement
from .models import PurchaseItem, PurchaseOrder, Supplier, SupplierPayment


@transaction.atomic
def create_supplier(clinic, data: dict, *, user=None) -> Supplier:
    code = data.pop("supplier_code", None) or generate_formatted_number(clinic, "supplier", "SUP", pad=4)
    return Supplier.objects.create(
        clinic=clinic,
        supplier_code=code,
        created_by=user,
        updated_by=user,
        **data,
    )


@transaction.atomic
def create_purchase_order(clinic, *, supplier, items: list[dict], discount=Decimal("0.00"), order_date=None, expected_arrival=None, notes="", user=None) -> PurchaseOrder:
    if not items:
        raise BusinessRuleError("At least one item is required for a Purchase Order.")
    po_number = generate_formatted_number(clinic, "po", "PO", pad=5)
    po = PurchaseOrder.objects.create(
        clinic=clinic,
        po_number=po_number,
        supplier=supplier,
        discount=Decimal(str(discount or 0)),
        expected_arrival=expected_arrival,
        notes=notes,
        created_by=user,
        updated_by=user,
        **({"order_date": order_date} if order_date else {}),
    )
    subtotal = Decimal("0.00")
    for item in items:
        pi = PurchaseItem.objects.create(
            clinic=clinic,
            purchase_order=po,
            product=item["product"],
            quantity=int(item["quantity"]),
            unit_cost=Decimal(str(item["unit_cost"])),
            discount=Decimal(str(item.get("discount") or 0)),
            created_by=user,
            updated_by=user,
        )
        subtotal += pi.line_total
    po.subtotal = subtotal
    po.total = max(Decimal("0.00"), subtotal - po.discount)
    po.save(update_fields=["subtotal", "total", "updated_at"])
    log_audit(action="create", model="PurchaseOrder", object_id=str(po.pk), user=user, clinic=clinic)
    return po


@transaction.atomic
def receive_purchase_items(po: PurchaseOrder, received_items: list[dict], *, user=None) -> PurchaseOrder:
    if po.status == "Cancelled":
        raise BusinessRuleError("Cannot receive stock for a cancelled PO.")

    for entry in received_items:
        item = po.items.select_for_update().filter(pk=entry["item_id"]).first()
        if not item:
            continue
        qty_now = int(entry.get("quantity") or 0)
        if qty_now <= 0:
            continue
        remaining = item.quantity - item.received_quantity
        if qty_now > remaining:
            raise BusinessRuleError(f"Cannot receive {qty_now} for {item.product.name}; only {remaining} remaining.")
        item.received_quantity += qty_now
        item.save(update_fields=["received_quantity", "updated_at"])

        record_stock_movement(
            product=item.product,
            movement_type="PURCHASE_RECEIPT",
            signed_quantity=qty_now,
            unit_cost=item.unit_cost,
            reference_type="PurchaseOrder",
            reference_id=str(po.pk),
            batch_no=entry.get("batch_no", ""),
            reason=f"PO {po.po_number} receipt",
            user=user,
        )

    all_items = list(po.items.all())
    if all(i.received_quantity >= i.quantity for i in all_items):
        po.status = "Received"
    elif any(i.received_quantity > 0 for i in all_items):
        po.status = "Partially Received"
    po.updated_by = user
    po.save(update_fields=["status", "updated_by", "updated_at"])
    log_audit(action="receive_po", model="PurchaseOrder", object_id=str(po.pk), user=user, clinic=po.clinic)
    return po


@transaction.atomic
def record_supplier_payment(po: PurchaseOrder, *, amount: Decimal, method: str = "Bank Transfer", reference: str = "", user=None) -> SupplierPayment:
    amt = Decimal(str(amount))
    if amt <= 0:
        raise BusinessRuleError("Payment amount must be positive.")
    pay = SupplierPayment.objects.create(
        clinic=po.clinic,
        supplier=po.supplier,
        purchase_order=po,
        amount=amt,
        method=method,
        reference=reference,
        created_by=user,
        updated_by=user,
    )
    po.paid_amount += amt
    po.updated_by = user
    po.save(update_fields=["paid_amount", "updated_by", "updated_at"])
    log_audit(action="supplier_payment", model="PurchaseOrder", object_id=str(po.pk), after={"amount": str(amt)}, user=user, clinic=po.clinic)
    return pay
