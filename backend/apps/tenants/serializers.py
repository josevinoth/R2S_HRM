from rest_framework import serializers
from apps.accounts.models import User
from apps.subscriptions.models import Subscription
from apps.tenants.models import Branch, PlatformConfiguration, Tenant
from apps.tenants.validators import validate_company_logo


class TenantSerializer(serializers.ModelSerializer):
    employee_count = serializers.SerializerMethodField()
    active_subscription = serializers.SerializerMethodField()
    company_logo = serializers.ImageField(
        required=False, allow_null=True, validators=[validate_company_logo]
    )

    class Meta:
        model = Tenant
        fields = [
            "id",
            "tenant_code",
            "company_name",
            "legal_company_name",
            "company_logo",
            "company_email",
            "company_phone",
            "registered_address",
            "country",
            "state",
            "city",
            "pincode",
            "timezone",
            "currency",
            "date_format",
            "financial_year_start",
            "status",
            "employee_limit",
            "employee_count",
            "active_subscription",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "tenant_code", "created_at", "updated_at"]

    def get_employee_count(self, obj):
        from apps.core.models import EmployeeRecord
        from common.tenant_context import platform_unscoped_context
        with platform_unscoped_context():
            return EmployeeRecord.unscoped_objects.filter(tenant=obj).count()

    def get_active_subscription(self, obj):
        sub = (
            obj.subscriptions.select_related("subscription_plan")
            .order_by("-created_at")
            .first()
        )
        if not sub:
            return None
        return {
            "id": sub.id,
            "plan_id": sub.subscription_plan_id,
            "plan_name": sub.subscription_plan.plan_name,
            "plan_code": sub.subscription_plan.plan_code,
            "billing_cycle": sub.billing_cycle,
            "subscription_status": sub.subscription_status,
            "payment_status": sub.payment_status,
            "billing_employee_count": sub.billing_employee_count,
            "monthly_amount": str(sub.monthly_amount),
            "annual_amount": str(sub.annual_amount),
            "end_date": sub.end_date,
            "enabled_modules": sub.subscription_plan.enabled_modules,
        }


class CustomerRegistrationSerializer(serializers.Serializer):
    company_name = serializers.CharField(max_length=255)
    legal_company_name = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    company_logo = serializers.ImageField(
        required=False, allow_null=True, validators=[validate_company_logo]
    )
    company_email = serializers.EmailField()
    company_phone = serializers.CharField(max_length=30, required=False, allow_blank=True, default="")
    registered_address = serializers.CharField(required=False, allow_blank=True, default="")
    country = serializers.CharField(max_length=100, required=False, default="India")
    state = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    city = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    pincode = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")
    timezone = serializers.CharField(max_length=64, required=False, default="Asia/Kolkata")
    currency = serializers.CharField(max_length=10, required=False, default="INR")
    date_format = serializers.CharField(max_length=32, required=False, default="DD/MM/YYYY")
    financial_year_start = serializers.CharField(max_length=20, required=False, default="April")

    plan_id = serializers.IntegerField()
    billing_cycle = serializers.ChoiceField(
        choices=Subscription.BillingCycle.choices, default=Subscription.BillingCycle.MONTHLY
    )
    employee_limit = serializers.IntegerField(min_value=1, default=500)
    start_as_trial = serializers.BooleanField(default=False)
    activate_immediately = serializers.BooleanField(default=True)

    admin_first_name = serializers.CharField(max_length=100)
    admin_last_name = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    admin_email = serializers.EmailField()
    admin_phone = serializers.CharField(max_length=30, required=False, allow_blank=True, default="")
    admin_password = serializers.CharField(write_only=True, required=False, allow_blank=True)


class BranchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Branch
        fields = ["id", "name", "code", "address", "city", "state", "country", "is_head_office", "is_active"]
        read_only_fields = ["id"]


class PlatformConfigurationSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlatformConfiguration
        fields = [
            "id",
            "platform_name",
            "support_email",
            "default_currency",
            "default_timezone",
            "maintenance_mode",
            "max_failed_login_attempts",
            "lockout_minutes",
            "razorpay_enabled",
            "settings_json",
            "updated_at",
        ]
        read_only_fields = ["id", "updated_at"]


class CompanyUserCreateSerializer(serializers.Serializer):
    employee_id = serializers.IntegerField(required=False, allow_null=True)
    email = serializers.EmailField()
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True, default="")
    role_id = serializers.IntegerField()
    password = serializers.CharField(write_only=True, required=False, allow_blank=True)


class CompanyUserUpdateSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=100, required=False)
    last_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    email = serializers.EmailField(required=False)
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True)
    status = serializers.ChoiceField(choices=User.Status.choices, required=False)
    role_id = serializers.IntegerField(required=False)
    role_code = serializers.CharField(max_length=60, required=False)
    password = serializers.CharField(write_only=True, required=False, allow_blank=True, min_length=8)


class SaasUserUpdateSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=100, required=False)
    last_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    email = serializers.EmailField(required=False)
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True)
    status = serializers.ChoiceField(choices=User.Status.choices, required=False)
    password = serializers.CharField(write_only=True, required=False, allow_blank=True, min_length=8)
