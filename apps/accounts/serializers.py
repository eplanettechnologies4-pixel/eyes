from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import AccessLog, Role, RolePermission

User = get_user_model()


class RolePermissionSerializer(serializers.ModelSerializer):
    module_label = serializers.CharField(source="get_module_display", read_only=True)

    class Meta:
        model = RolePermission
        fields = [
            "id",
            "module",
            "module_label",
            "can_view",
            "can_create",
            "can_edit",
            "can_delete",
            "can_print",
            "can_export",
            "can_discount",
            "can_refund",
            "can_manage_payments",
        ]


class RoleSerializer(serializers.ModelSerializer):
    permissions = RolePermissionSerializer(many=True, read_only=True)

    class Meta:
        model = Role
        fields = ["id", "name", "description", "permissions"]


class UserSerializer(serializers.ModelSerializer):
    role_name = serializers.CharField(read_only=True)
    display_name = serializers.CharField(read_only=True)
    password = serializers.CharField(write_only=True, required=False, min_length=8)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "display_name",
            "phone",
            "designation",
            "role",
            "role_name",
            "branch",
            "is_active",
            "last_login",
            "last_login_ip",
            "password",
        ]
        read_only_fields = ["last_login", "last_login_ip"]

    def create(self, validated_data):
        password = validated_data.pop("password", None) or User.objects.make_random_password()
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class AccessLogSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = AccessLog
        fields = ["id", "username", "action", "ip", "user_agent", "timestamp"]
