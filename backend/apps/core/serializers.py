from rest_framework import serializers
from apps.core.models import (
    AttendanceRecord,
    DocumentRecord,
    EmployeeRecord,
    SalaryComponent,
    SalaryRecord,
    SalaryStructure,
    StatutoryConfiguration,
)


class EmployeeRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmployeeRecord
        fields = [
            "id",
            "employee_code",
            "first_name",
            "last_name",
            "email",
            "department",
            "designation",
            "employment_status",
            "date_of_joining",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class SalaryRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = SalaryRecord
        fields = ["id", "employee", "ctc_annual", "basic_monthly", "tax_regime", "effective_from", "created_at"]
        read_only_fields = ["id", "created_at"]


class AttendanceRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = AttendanceRecord
        fields = ["id", "employee", "attendance_date", "status", "check_in", "check_out", "created_at"]
        read_only_fields = ["id", "created_at"]


class DocumentRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentRecord
        fields = ["id", "employee", "title", "category", "file_key", "uploaded_by", "created_at"]
        read_only_fields = ["id", "uploaded_by", "created_at"]


class StatutoryConfigurationSerializer(serializers.ModelSerializer):
    class Meta:
        model = StatutoryConfiguration
        fields = [
            "id",
            "statutory_type",
            "state",
            "financial_year",
            "effective_from",
            "effective_to",
            "config_data",
            "is_active",
        ]


class SalaryComponentSerializer(serializers.ModelSerializer):
    class Meta:
        model = SalaryComponent
        fields = ["id", "name", "code", "component_type", "is_taxable", "is_statutory", "is_active"]


class SalaryStructureSerializer(serializers.ModelSerializer):
    class Meta:
        model = SalaryStructure
        fields = ["id", "name", "payroll_frequency", "default_tax_regime", "components", "is_active"]
