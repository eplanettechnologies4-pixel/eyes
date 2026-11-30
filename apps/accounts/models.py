import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models

from apps.core.models import TimestampedSoftDeleteModel
from .constants import MODULES


class Role(TimestampedSoftDeleteModel):
    ROLE_NAMES = [
        ("Admin", "Admin / Owner"),
        ("Doctor", "Doctor"),
        ("Receptionist", "Receptionist"),
        ("Optician", "Optician"),
        ("Accountant", "Accountant"),
    ]

    clinic = models.ForeignKey(
        "clinic.Clinic",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="roles",
    )
    name = models.CharField(max_length=50, db_index=True)
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["clinic", "name"], name="uniq_role_clinic_name"),
        ]

    def __str__(self):
        return self.name


class RolePermission(TimestampedSoftDeleteModel):
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="permissions")
    module = models.CharField(max_length=50, choices=MODULES, db_index=True)
    can_view = models.BooleanField(default=False)
    can_create = models.BooleanField(default=False)
    can_edit = models.BooleanField(default=False)
    can_delete = models.BooleanField(default=False)
    can_print = models.BooleanField(default=False)
    can_export = models.BooleanField(default=False)
    can_discount = models.BooleanField(default=False)
    can_refund = models.BooleanField(default=False)
    can_manage_payments = models.BooleanField(default=False)

    class Meta:
        ordering = ["role", "module"]
        constraints = [
            models.UniqueConstraint(fields=["role", "module"], name="uniq_role_module_perm"),
        ]

    def __str__(self):
        return f"{self.role.name} -> {self.module}"


class User(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.ForeignKey(
        "clinic.Clinic",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="users",
    )
    branch = models.ForeignKey(
        "clinic.Branch",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users",
    )
    role = models.ForeignKey(
        Role,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users",
    )
    phone = models.CharField(max_length=30, blank=True)
    avatar = models.ImageField(upload_to="users/avatars/", null=True, blank=True)
    designation = models.CharField(max_length=120, blank=True)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ["first_name", "username"]

    @property
    def display_name(self) -> str:
        full = self.get_full_name().strip()
        return full or self.username

    @property
    def initials(self) -> str:
        parts = self.display_name.split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][0]).upper()
        return self.display_name[:2].upper()

    @property
    def role_name(self) -> str:
        if self.is_superuser:
            return "Admin"
        return self.role.name if self.role else "Staff"

    def has_module_perm(self, module: str, action: str = "view") -> bool:
        if not self.is_active:
            return False
        if self.is_superuser:
            return True
        if not self.role_id:
            return False
        if self.role.name == "Admin":
            return True

        field_map = {
            "view": "can_view",
            "create": "can_create",
            "edit": "can_edit",
            "delete": "can_delete",
            "print": "can_print",
            "export": "can_export",
            "discount": "can_discount",
            "refund": "can_refund",
            "manage_payments": "can_manage_payments",
        }
        field = field_map.get(action, "can_view")
        return RolePermission.objects.filter(
            role_id=self.role_id, module=module, is_deleted=False, **{field: True}
        ).exists()

    def get_permissions_dict(self) -> dict[str, dict[str, bool]]:
        perms = {}
        if self.is_superuser or (self.role and self.role.name == "Admin"):
            for mod_key, _ in MODULES:
                perms[mod_key] = {
                    "view": True,
                    "create": True,
                    "edit": True,
                    "delete": True,
                    "print": True,
                    "export": True,
                    "discount": True,
                    "refund": True,
                    "manage_payments": True,
                }
            return perms

        if not self.role_id:
            return perms

        for rp in RolePermission.objects.filter(role_id=self.role_id, is_deleted=False):
            perms[rp.module] = {
                "view": rp.can_view,
                "create": rp.can_create,
                "edit": rp.can_edit,
                "delete": rp.can_delete,
                "print": rp.can_print,
                "export": rp.can_export,
                "discount": rp.can_discount,
                "refund": rp.can_refund,
                "manage_payments": rp.can_manage_payments,
            }
        return perms

    def get_landing_url(self) -> str:
        role = self.role_name
        mapping = {
            "Doctor": "/queue/",
            "Receptionist": "/appointments/",
            "Optician": "/optical/",
            "Accountant": "/billing/",
        }
        return mapping.get(role, "/")


class AccessLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.ForeignKey(
        "clinic.Clinic",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="access_logs",
    )
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="access_logs",
    )
    action = models.CharField(max_length=50, db_index=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=500, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-timestamp"]
