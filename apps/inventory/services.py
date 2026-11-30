from decimal import Decimal
from django.db import transaction

from apps.clinic.services import get_clinic_settings
from apps.core.audit import log_audit
from apps.core.exceptions import BusinessRuleError
from .models import Product, StockMovement


@transaction.atomic
def record_stock_movement(
    *,
    product: Product,
    movement_type: str,
    signed_quantity: int,
    unit_cost: Decimal | None = None,
    reference_type: str = "",
    reference_id: str = "",
    batch_no: str = "",
    expiry_date=None,
    reason: str = "",
    user=None,
) -> StockMovement:
    locked_product = Product.objects.select_for_update().get(pk=product.pk)
    settings_obj = get_clinic_settings(locked_product.clinic)

    new_balance = locked_product.stock_quantity + int(signed_quantity)
    if new_balance < 0 and not settings_obj.allow_negative_stock:
        raise BusinessRuleError(
            f"Insufficient stock for {locked_product.name} (available: {locked_product.stock_quantity}, requested: {abs(signed_quantity)}).",
            code="insufficient_stock",
            fields={"quantity": ["Insufficient stock available."]},
        )

    locked_product.stock_quantity = new_balance
    if user and getattr(user, "is_authenticated", False):
        locked_product.updated_by = user
    locked_product.save(update_fields=["stock_quantity", "updated_by", "updated_at"])

    movement = StockMovement.objects.create(
        clinic=locked_product.clinic,
        product=locked_product,
        movement_type=movement_type,
        quantity=int(signed_quantity),
        unit_cost=unit_cost if unit_cost is not None else locked_product.purchase_price,
        balance_after=new_balance,
        reference_type=reference_type,
        reference_id=str(reference_id or ""),
        batch_no=batch_no,
        expiry_date=expiry_date,
        reason=reason,
        performed_by=user if getattr(user, "is_authenticated", False) else None,
        created_by=user if getattr(user, "is_authenticated", False) else None,
        updated_by=user if getattr(user, "is_authenticated", False) else None,
    )
    log_audit(
        action="stock_movement",
        model="StockMovement",
        object_id=str(movement.pk),
        after={"product": locked_product.sku, "type": movement_type, "qty": signed_quantity, "balance": new_balance},
        user=user,
        clinic=locked_product.clinic,
    )
    return movement
