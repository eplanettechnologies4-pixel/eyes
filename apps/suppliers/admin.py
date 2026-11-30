from django.contrib import admin

from .models import PurchaseItem, PurchaseOrder, Supplier, SupplierPayment

admin.site.register(Supplier)
admin.site.register(PurchaseOrder)
admin.site.register(PurchaseItem)
admin.site.register(SupplierPayment)
