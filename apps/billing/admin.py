from django.contrib import admin

from .models import Invoice, InvoiceItem, Payment, Refund

admin.site.register(Invoice)
admin.site.register(InvoiceItem)
admin.site.register(Payment)
admin.site.register(Refund)
