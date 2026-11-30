from decimal import Decimal
from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class Product(BaseModel):
    CATEGORY_CHOICES = [
        ("Frames", "Frames"),
        ("Spectacle Lenses", "Spectacle Lenses"),
        ("Contact Lenses", "Contact Lenses"),
        ("Eye Drops/Clinic Supplies", "Eye Drops / Clinic Supplies"),
        ("Diagnostic Supplies", "Diagnostic Supplies"),
        ("Accessories", "Accessories"),
        ("Other", "Other"),
    ]

    sku = models.CharField(max_length=50, db_index=True)
    barcode = models.CharField(max_length=64, blank=True, db_index=True)
    name = models.CharField(max_length=200, db_index=True)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default="Frames", db_index=True)
    brand = models.CharField(max_length=120, blank=True)
    model = models.CharField(max_length=120, blank=True)
    supplier = models.ForeignKey(
        "suppliers.Supplier",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
    )
    purchase_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    sale_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    stock_quantity = models.IntegerField(default=0)
    minimum_stock = models.PositiveIntegerField(default=5)
    unit = models.CharField(max_length=20, default="pcs")
    expiry_date = models.DateField(null=True, blank=True, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["clinic", "sku"], name="uniq_product_sku_per_clinic"),
        ]

    @property
    def stock_status(self) -> str:
        if self.stock_quantity <= 0:
            return "Out of Stock"
        if self.expiry_date and self.expiry_date <= timezone.localdate():
            return "Expiring"
        if self.stock_quantity <= self.minimum_stock:
            return "Low Stock"
        return "In Stock"

    def __str__(self):
        return f"{self.sku} - {self.name}"


class FrameDetail(BaseModel):
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name="frame_detail")
    frame_type = models.CharField(max_length=50, default="Full Rim")  # Full Rim, Half Rim, Rimless
    color = models.CharField(max_length=50, blank=True)
    size = models.CharField(max_length=40, blank=True)
    material = models.CharField(max_length=50, blank=True)  # Acetate, Titanium, Metal, TR90
    gender_target = models.CharField(max_length=30, default="Unisex")


class LensDetail(BaseModel):
    LENS_TYPE_CHOICES = [
        ("Single Vision", "Single Vision"),
        ("Bifocal", "Bifocal"),
        ("Progressive", "Progressive"),
    ]

    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name="lens_detail")
    lens_type = models.CharField(max_length=30, choices=LENS_TYPE_CHOICES, default="Single Vision")
    index = models.CharField(max_length=20, default="1.56")
    sph_range = models.CharField(max_length=50, blank=True)
    cyl_range = models.CharField(max_length=50, blank=True)
    coating = models.CharField(max_length=80, blank=True)  # Anti-Reflective, Blue Cut, Photochromic
    tint_color = models.CharField(max_length=40, blank=True)


class StockMovement(BaseModel):
    MOVEMENT_CHOICES = [
        ("STOCK_IN", "Stock In"),
        ("STOCK_OUT", "Stock Out"),
        ("SALE", "Sale"),
        ("PURCHASE_RECEIPT", "Purchase Receipt"),
        ("SUPPLIER_RETURN", "Supplier Return"),
        ("ADJUSTMENT", "Adjustment"),
        ("DAMAGE", "Damage"),
        ("OPENING", "Opening Stock"),
    ]

    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="movements")
    movement_type = models.CharField(max_length=30, choices=MOVEMENT_CHOICES, db_index=True)
    quantity = models.IntegerField()
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    balance_after = models.IntegerField()
    reference_type = models.CharField(max_length=50, blank=True)
    reference_id = models.CharField(max_length=64, blank=True)
    batch_no = models.CharField(max_length=60, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    reason = models.CharField(max_length=255, blank=True)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="stock_movements",
    )

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValueError("StockMovement records are append-only and cannot be edited.")
        super().save(*args, **kwargs)
