from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import AccessLog, Role, RolePermission, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "first_name", "last_name", "role", "clinic", "is_active")
    list_filter = ("is_active", "role", "clinic")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("VISIONCARE", {"fields": ("clinic", "branch", "role", "phone", "designation", "avatar")}),
    )


admin.site.register(Role)
admin.site.register(RolePermission)
admin.site.register(AccessLog)
