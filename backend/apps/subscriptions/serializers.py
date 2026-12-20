from rest_framework import serializers
from apps.subscriptions.models import (
    BillableEmployeePolicy,
    Invoice,
    Subscription,
    SubscriptionPlan,
)


class SubscriptionPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionPlan
        fields = [
            "id",
            "plan_name",
            "plan_code",
            "monthly_price_per_employee",
            "annual_price_per_employee",
            "minimum_employee_count",
            "maximum_employee_count",
            "trial_days",
            "enabled_modules",
            "storage_limit",
            "support_level",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class SubscriptionSerializer(serializers.ModelSerializer):
    tenant_code = serializers.CharField(source="tenant.tenant_code", read_only=True)
    company_name = serializers.CharField(source="tenant.company_name", read_only=True)
    plan_name = serializers.CharField(source="subscription_plan.plan_name", read_only=True)
    plan_code = serializers.CharField(source="subscription_plan.plan_code", read_only=True)
    enabled_modules = serializers.JSONField(source="subscription_plan.enabled_modules", read_only=True)

    class Meta:
        model = Subscription
        fields = [
            "id",
            "tenant",
            "tenant_code",
            "company_name",
            "subscription_plan",
            "plan_name",
            "plan_code",
            "enabled_modules",
            "billing_cycle",
            "start_date",
            "end_date",
            "trial_end_date",
            "grace_period_days",
            "grace_period_end_date",
            "billing_employee_count",
            "monthly_amount",
            "annual_amount",
            "subscription_status",
            "payment_status",
            "renewal_date",
            "created_at",
        ]
        read_only_fields = ["id", "monthly_amount", "annual_amount", "created_at"]


class InvoiceSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="tenant.company_name", read_only=True)
    tenant_code = serializers.CharField(source="tenant.tenant_code", read_only=True)
    company_email = serializers.CharField(source="tenant.company_email", read_only=True)
    company_address = serializers.CharField(source="tenant.registered_address", read_only=True)
    plan_name = serializers.CharField(source="subscription.subscription_plan.plan_name", read_only=True)
    billing_cycle = serializers.CharField(source="subscription.billing_cycle", read_only=True)

    class Meta:
        model = Invoice
        fields = [
            "id",
            "invoice_number",
            "tenant",
            "tenant_code",
            "company_name",
            "company_email",
            "company_address",
            "subscription",
            "plan_name",
            "billing_cycle",
            "billing_period_start",
            "billing_period_end",
            "employee_count",
            "unit_price",
            "subtotal",
            "tax_amount",
            "total_amount",
            "currency",
            "status",
            "issued_at",
            "due_date",
            "paid_at",
            "payment_reference",
            "payment_method",
        ]


class BillableEmployeePolicySerializer(serializers.ModelSerializer):
    class Meta:
        model = BillableEmployeePolicy
        fields = ["id", "tenant", "billable_statuses", "notes", "updated_at"]
