from rest_framework import serializers
from apps.enterprise.models import (
    Announcement,
    Asset,
    CompanyPolicy,
    ExitRequest,
    PolicyAcknowledgement,
)


class AssetSerializer(serializers.ModelSerializer):
    assigned_to_name = serializers.CharField(source="assigned_to.full_name", read_only=True, default=None)
    assigned_to_code = serializers.CharField(source="assigned_to.employee_code", read_only=True, default=None)

    class Meta:
        model = Asset
        fields = [
            "id", "asset_tag", "name", "category", "make", "model_name", "serial_number",
            "purchase_date", "purchase_cost", "assigned_to", "assigned_to_name",
            "assigned_to_code", "assigned_date", "status", "notes", "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class ExitRequestSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)

    class Meta:
        model = ExitRequest
        fields = [
            "id", "employee", "employee_code", "employee_name",
            "resignation_date", "last_working_day", "notice_period_days",
            "reason", "status", "clearance_completed",
            "leave_encashment_amount", "gratuity_amount", "deductions_amount",
            "fnf_net_payable", "settlement_remarks", "created_at",
        ]
        read_only_fields = [
            "id", "status", "clearance_completed", "leave_encashment_amount",
            "fnf_net_payable", "created_at",
        ]


class AnnouncementSerializer(serializers.ModelSerializer):
    published_by_email = serializers.CharField(source="published_by.email", read_only=True, default=None)

    class Meta:
        model = Announcement
        fields = [
            "id", "title", "content", "priority", "published_by_email",
            "expires_on", "is_active", "created_at",
        ]


class CompanyPolicySerializer(serializers.ModelSerializer):
    acknowledgement_count = serializers.SerializerMethodField()

    class Meta:
        model = CompanyPolicy
        fields = [
            "id", "title", "code", "version", "category", "content",
            "is_active", "acknowledgement_count", "created_at",
        ]

    def get_acknowledgement_count(self, obj):
        return obj.acknowledgements.count()


class PolicyAcknowledgementSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    policy_title = serializers.CharField(source="policy.title", read_only=True)

    class Meta:
        model = PolicyAcknowledgement
        fields = ["id", "policy", "policy_title", "employee", "employee_name", "acknowledged_at"]
