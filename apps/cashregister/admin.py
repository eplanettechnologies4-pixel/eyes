from django.contrib import admin

from .models import CashAdjustment, CashDeposit, CashRegisterDay

admin.site.register(CashRegisterDay)
admin.site.register(CashDeposit)
admin.site.register(CashAdjustment)
