from decimal import Decimal
from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class Supplier(BaseModel):
    supplier_code = models.CharField(max_length=32, db_index=True)
    company_name = models.CharField(max_length=200, db_index=True)
    contact_person = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=30)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["company_name"]
        constraints = [
            models.UniqueConstraint(fields=["clinic", "supplier_code"], name="uniq_supplier_code_per_clinic"),
        ]

    @property
    def total_purchases(self) -> Decimal:
        return sum(
            (po.total for po in self.purchase_orders.filter(is_deleted=False).exclude(status="Cancelled")),
            Decimal("0.00"),
        )

    @property
    def total_paid(self) -> Decimal:
        return sum((p.amount for p in self.payments.filter(is_deleted=False)), Decimal("0.00"))

    @property
    def outstanding_payable(self) -> Decimal:
        return max(Decimal("0.00"), self.total_purchases - self.total_paid)

    def __str__(self):
        return f"{self.supplier_code} - {self.company_name}"


class PurchaseOrder(BaseModel):
    STATUS_CHOICES = [
        ("Draft", "Draft"),
        ("Ordered", "Ordered"),
        ("Partially Received", "Partially Received"),
        ("Received", "Received"),
        ("Cancelled", "Cancelled"),
    ]

    po_number = models.CharField(max_length=32, db_index=True)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="purchase_orders")
    order_date = models.DateField(default=timezone.localdate, db_index=True)
    expected_arrival = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default="Draft", db_index=True)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    discount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    paid_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-order_date", "-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["clinic", "po_number"], name="uniq_po_number_per_clinic"),
        ]

    @property
    def balance(self) -> Decimal:
        return max(Decimal("0.00"), self.total - self.paid_amount)

    def __str__(self):
        return f"{self.po_number} - {self.supplier.company_name}"


class PurchaseItem(BaseModel):
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("inventory.Product", on_delete=models.PROTECT, related_name="purchase_items")
    quantity = models.PositiveIntegerField()
    received_quantity = models.PositiveIntegerField(default=0)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)
    discount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    line_total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    def save(self, *args, **kwargs):
        self.line_total = max(Decimal("0.00"), (Decimal(self.quantity) * self.unit_cost) - self.discount)
        super().save(*args, **kwargs)


class SupplierPayment(BaseModel):
    METHOD_CHOICES = [
        ("Cash", "Cash"),
        ("Bank Transfer", "Bank Transfer"),
        ("Cheque", "Cheque"),
        ("Online", "Online"),
    ]

    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="payments")
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.PROTECT, related_name="payments", null=True, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=30, choices=METHOD_CHOICES, default="Bank Transfer")
    date = models.DateField(default=timezone.localdate)
    reference = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ["-date", "-created_at"]
