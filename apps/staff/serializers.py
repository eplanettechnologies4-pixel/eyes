from rest_framework import serializers

from .models import Doctor, DoctorSchedule, StaffProfile


class DoctorScheduleSerializer(serializers.ModelSerializer):
    weekday_name = serializers.CharField(source="get_weekday_display", read_only=True)

    class Meta:
        model = DoctorSchedule
        fields = ["id", "doctor", "weekday", "weekday_name", "start_time", "end_time", "slot_minutes", "is_working"]


class DoctorSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    phone = serializers.CharField(source="user.phone", read_only=True)
    schedules = DoctorScheduleSerializer(many=True, read_only=True)

    class Meta:
        model = Doctor
        fields = [
            "id",
            "user",
            "staff_id",
            "full_name",
            "email",
            "phone",
            "qualifications",
            "specialization",
            "consultation_fee",
            "bio",
            "is_available",
            "schedules",
        ]


class StaffProfileSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source="user.display_name", read_only=True)
    role_name = serializers.CharField(source="user.role_name", read_only=True)
    phone = serializers.CharField(source="user.phone", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = StaffProfile
        fields = [
            "id",
            "user",
            "staff_id",
            "full_name",
            "role_name",
            "phone",
            "email",
            "department",
            "joining_date",
            "status",
        ]
