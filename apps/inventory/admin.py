from django.contrib import admin

from .models import FrameDetail, LensDetail, Product, StockMovement

admin.site.register(Product)
admin.site.register(FrameDetail)
admin.site.register(LensDetail)
admin.site.register(StockMovement)
