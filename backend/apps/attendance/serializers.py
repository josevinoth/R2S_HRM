from rest_framework import serializers
from apps.attendance.models import (
    AttendanceLog,
    AttendanceRegularization,
    EmployeeShiftAssignment,
    Holiday,
    Shift,
    Timesheet,
    TimesheetEntry,
)


class ShiftSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shift
        fields = [
            "id", "name", "code", "start_time", "end_time", "grace_minutes",
            "half_day_hours", "full_day_hours", "weekly_off_days", "is_default", "is_active",
        ]


class EmployeeShiftAssignmentSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)
    shift_name = serializers.CharField(source="shift.name", read_only=True)

    class Meta:
        model = EmployeeShiftAssignment
        fields = [
            "id", "employee", "employee_name", "employee_code", "shift",
            "shift_name", "effective_from", "effective_to", "is_active",
        ]


class HolidaySerializer(serializers.ModelSerializer):
    branch_name = serializers.CharField(source="branch.name", read_only=True, default="All Branches")

    class Meta:
        model = Holiday
        fields = ["id", "name", "date", "holiday_type", "branch", "branch_name", "is_optional"]


class AttendanceLogSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)
    shift_name = serializers.CharField(source="shift.name", read_only=True, default=None)

    class Meta:
        model = AttendanceLog
        fields = [
            "id", "employee", "employee_code", "employee_name", "attendance_date",
            "shift", "shift_name", "check_in", "check_out", "work_hours",
            "status", "is_late", "late_minutes", "source", "latitude", "longitude", "remarks",
        ]


class AttendanceRegularizationSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)

    class Meta:
        model = AttendanceRegularization
        fields = [
            "id", "employee", "employee_code", "employee_name", "attendance_date",
            "requested_check_in", "requested_check_out", "reason", "status",
            "reviewed_by", "reviewed_at", "review_remarks", "created_at",
        ]
        read_only_fields = ["id", "status", "reviewed_by", "reviewed_at", "review_remarks", "created_at"]


class TimesheetEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = TimesheetEntry
        fields = [
            "id", "timesheet", "work_date", "project_name", "task_description",
            "start_time", "end_time", "hours_worked", "is_billable", "created_at",
        ]
        read_only_fields = ["id", "timesheet", "created_at"]


class TimesheetSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)
    biometric_enabled = serializers.BooleanField(source="employee.biometric_enabled", read_only=True)
    reviewed_by_email = serializers.CharField(source="reviewed_by.email", read_only=True, default=None)
    entries = TimesheetEntrySerializer(many=True, read_only=True)

    class Meta:
        model = Timesheet
        fields = [
            "id", "employee", "employee_code", "employee_name", "biometric_enabled",
            "week_start_date", "week_end_date", "status", "total_hours", "billable_hours",
            "notes", "submitted_at", "reviewed_by_email", "reviewed_at", "review_remarks",
            "entries", "created_at",
        ]
        read_only_fields = [
            "id", "week_end_date", "status", "total_hours", "billable_hours",
            "submitted_at", "reviewed_by_email", "reviewed_at", "review_remarks", "created_at",
        ]
