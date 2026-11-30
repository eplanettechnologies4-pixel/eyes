from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "action", "model", "object_id", "user", "clinic", "ip")
    list_filter = ("action", "model", "clinic")
    search_fields = ("object_id", "user__username", "model")
    readonly_fields = ("id", "clinic", "user", "action", "model", "object_id", "before", "after", "ip", "user_agent", "timestamp")
