from rest_framework import serializers
from apps.leaves.models import CompOffRequest, LeaveBalance, LeaveRequest, LeaveType


class LeaveTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeaveType
        fields = [
            "id", "name", "code", "annual_quota", "accrual_type",
            "carry_forward_allowed", "max_carry_forward", "is_paid",
            "requires_approval", "is_active",
        ]


class LeaveBalanceSerializer(serializers.ModelSerializer):
    leave_type_name = serializers.CharField(source="leave_type.name", read_only=True)
    leave_type_code = serializers.CharField(source="leave_type.code", read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    available = serializers.DecimalField(max_digits=6, decimal_places=2, read_only=True)

    class Meta:
        model = LeaveBalance
        fields = [
            "id", "employee", "employee_name", "leave_type", "leave_type_name",
            "leave_type_code", "year", "allocated", "carried_forward",
            "used", "pending", "available",
        ]


class LeaveRequestSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)
    leave_type_name = serializers.CharField(source="leave_type.name", read_only=True)

    class Meta:
        model = LeaveRequest
        fields = [
            "id", "employee", "employee_code", "employee_name", "leave_type",
            "leave_type_name", "start_date", "end_date", "is_half_day",
            "total_days", "reason", "status", "approved_by", "approved_at",
            "rejection_reason", "created_at",
        ]
        read_only_fields = [
            "id", "total_days", "status", "approved_by", "approved_at",
            "rejection_reason", "created_at",
        ]


class CompOffRequestSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)
    reviewed_by_email = serializers.CharField(source="reviewed_by.email", read_only=True, default=None)

    class Meta:
        model = CompOffRequest
        fields = [
            "id", "employee", "employee_code", "employee_name", "worked_date",
            "hours_worked", "days_credited", "reason", "status",
            "reviewed_by_email", "reviewed_at", "created_at",
        ]
        read_only_fields = ["id", "status", "reviewed_by_email", "reviewed_at", "created_at"]
