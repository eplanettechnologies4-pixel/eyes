from django.contrib import admin

from .models import OpticalOrder, OpticalOrderItem, OrderStatusHistory

admin.site.register(OpticalOrder)
admin.site.register(OpticalOrderItem)
admin.site.register(OrderStatusHistory)
