from rest_framework import serializers
from apps.employees.models import (
    Department,
    Designation,
    Employee,
    EmployeeDocument,
    EmployeeLifecycleEvent,
    EmployeeOnboardingTask,
)


def _mask_value(val: str, visible: int = 4) -> str:
    if not val:
        return ""
    if len(val) <= visible:
        return "*" * len(val)
    return "*" * (len(val) - visible) + val[-visible:]


class DepartmentSerializer(serializers.ModelSerializer):
    head_name = serializers.CharField(source="head_of_department.full_name", read_only=True, default=None)
    employee_count = serializers.SerializerMethodField()

    class Meta:
        model = Department
        fields = [
            "id",
            "name",
            "code",
            "parent_department",
            "head_of_department",
            "head_name",
            "description",
            "is_active",
            "employee_count",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]
        extra_kwargs = {
            "code": {"required": False, "allow_blank": True},
        }

    def get_employee_count(self, obj):
        return obj.employees.count()


class DesignationSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True, default=None)

    class Meta:
        model = Designation
        fields = [
            "id",
            "title",
            "code",
            "level",
            "department",
            "department_name",
            "description",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]
        extra_kwargs = {
            "code": {"required": False, "allow_blank": True},
        }


class EmployeeListSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()
    department_name = serializers.CharField(source="department.name", read_only=True, default=None)
    designation_title = serializers.CharField(source="designation.title", read_only=True, default=None)
    manager_name = serializers.CharField(source="reporting_manager.full_name", read_only=True, default=None)
    has_ess_account = serializers.SerializerMethodField()

    class Meta:
        model = Employee
        fields = [
            "id",
            "employee_code",
            "first_name",
            "last_name",
            "full_name",
            "email",
            "phone",
            "department",
            "department_name",
            "designation",
            "designation_title",
            "reporting_manager",
            "manager_name",
            "employment_type",
            "biometric_enabled",
            "employment_status",
            "date_of_joining",
            "has_ess_account",
            "created_at",
        ]

    def get_has_ess_account(self, obj):
        return obj.user_id is not None


class EmployeeDetailSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()
    department_name = serializers.CharField(source="department.name", read_only=True, default=None)
    designation_title = serializers.CharField(source="designation.title", read_only=True, default=None)
    manager_name = serializers.CharField(source="reporting_manager.full_name", read_only=True, default=None)
    branch_name = serializers.CharField(source="branch.name", read_only=True, default=None)
    has_ess_account = serializers.SerializerMethodField()
    masked_pan = serializers.SerializerMethodField()
    masked_bank_account = serializers.SerializerMethodField()

    class Meta:
        model = Employee
        fields = [
            "id",
            "employee_code",
            "first_name",
            "middle_name",
            "last_name",
            "full_name",
            "email",
            "personal_email",
            "phone",
            "date_of_birth",
            "gender",
            "marital_status",
            "blood_group",
            "branch",
            "branch_name",
            "department",
            "department_name",
            "designation",
            "designation_title",
            "reporting_manager",
            "manager_name",
            "employment_type",
            "biometric_enabled",
            "employment_status",
            "date_of_joining",
            "probation_end_date",
            "confirmation_date",
            "exit_date",
            "exit_reason",
            "current_address",
            "permanent_address",
            "city",
            "state",
            "pincode",
            "emergency_contact_name",
            "emergency_contact_phone",
            "emergency_contact_relation",
            "pan_number",
            "masked_pan",
            "uan_number",
            "esic_number",
            "bank_name",
            "bank_account_number",
            "masked_bank_account",
            "ifsc_code",
            "has_ess_account",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
        extra_kwargs = {
            "pan_number": {"write_only": True},
            "bank_account_number": {"write_only": True},
        }

    def get_has_ess_account(self, obj):
        return obj.user_id is not None

    def get_masked_pan(self, obj):
        return _mask_value(obj.pan_number, 4)

    def get_masked_bank_account(self, obj):
        return _mask_value(obj.bank_account_number, 4)


class EmployeeOnboardingTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmployeeOnboardingTask
        fields = [
            "id",
            "employee",
            "title",
            "category",
            "assigned_to",
            "due_date",
            "is_completed",
            "completed_at",
            "notes",
            "created_at",
        ]
        read_only_fields = ["id", "employee", "completed_at", "created_at"]


class EmployeeDocumentSerializer(serializers.ModelSerializer):
    uploaded_by_email = serializers.CharField(source="uploaded_by.email", read_only=True, default=None)

    class Meta:
        model = EmployeeDocument
        fields = [
            "id",
            "employee",
            "title",
            "category",
            "file",
            "file_name",
            "file_size",
            "is_verified",
            "verified_by",
            "uploaded_by_email",
            "expiry_date",
            "created_at",
        ]
        read_only_fields = ["id", "file_name", "file_size", "verified_by", "uploaded_by_email", "created_at"]


class EmployeeLifecycleEventSerializer(serializers.ModelSerializer):
    recorded_by_email = serializers.CharField(source="recorded_by.email", read_only=True, default=None)

    class Meta:
        model = EmployeeLifecycleEvent
        fields = [
            "id",
            "employee",
            "event_type",
            "effective_date",
            "previous_value",
            "new_value",
            "remarks",
            "recorded_by_email",
            "created_at",
        ]
        read_only_fields = ["id", "employee", "recorded_by_email", "created_at"]
