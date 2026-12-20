from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from apps.accounts.models import LoginHistory, TenantMembership, User, UserSession


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, style={"input_type": "password"})


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetPasswordSerializer(serializers.Serializer):
    token = serializers.UUIDField()
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        validate_password(value)
        return value


class ActivateAccountSerializer(serializers.Serializer):
    token = serializers.UUIDField()
    password = serializers.CharField(write_only=True, min_length=8)

    def validate_password(self, value):
        validate_password(value)
        return value


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        validate_password(value)
        return value


class TrialRegistrationSerializer(serializers.Serializer):
    company_name = serializers.CharField(max_length=255)
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=30)
    employee_count = serializers.IntegerField(min_value=1, max_value=50000, default=50)
    password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True, min_length=8)
    selected_modules = serializers.ListField(
        child=serializers.CharField(max_length=40),
        required=False,
        default=list,
    )

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        return attrs


class TenantSummarySerializer(serializers.Serializer):
    id = serializers.IntegerField()
    tenant_code = serializers.CharField()
    company_name = serializers.CharField()
    status = serializers.CharField()
    currency = serializers.CharField()
    timezone = serializers.CharField()


class UserProfileSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "phone",
            "is_super_admin",
            "status",
            "email_verified",
            "last_login",
            "last_login_ip",
            "created_at",
        ]
        read_only_fields = fields


class UserSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserSession
        fields = ["id", "ip_address", "user_agent", "is_revoked", "created_at", "expires_at"]


class LoginHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = LoginHistory
        fields = ["id", "email", "ip_address", "user_agent", "success", "failure_reason", "timestamp"]


class TenantMembershipSerializer(serializers.ModelSerializer):
    tenant_code = serializers.CharField(source="tenant.tenant_code", read_only=True)
    company_name = serializers.CharField(source="tenant.company_name", read_only=True)

    class Meta:
        model = TenantMembership
        fields = ["id", "tenant_id", "tenant_code", "company_name", "is_default", "is_active"]
