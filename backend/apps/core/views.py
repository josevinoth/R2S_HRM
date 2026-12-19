from rest_framework import viewsets
from common.permissions import HasTenantPermission
from apps.core.models import (
    AttendanceRecord,
    DocumentRecord,
    EmployeeRecord,
    SalaryRecord,
    StatutoryConfiguration,
)
from apps.core.serializers import (
    AttendanceRecordSerializer,
    DocumentRecordSerializer,
    EmployeeRecordSerializer,
    SalaryRecordSerializer,
    StatutoryConfigurationSerializer,
)


class EmployeeRecordViewSet(viewsets.ModelViewSet):
    serializer_class = EmployeeRecordSerializer
    permission_classes = [HasTenantPermission]
    permission_map = {
        "GET": "view_employee",
        "POST": "add_employee",
        "PUT": "edit_employee",
        "PATCH": "edit_employee",
        "DELETE": "delete_employee",
    }
    search_fields = ["employee_code", "first_name", "last_name", "email", "department"]
    filterset_fields = ["employment_status", "department"]

    def get_queryset(self):
        return EmployeeRecord.objects.filter(tenant=self.request.tenant).order_by("-created_at")

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)


class SalaryRecordViewSet(viewsets.ModelViewSet):
    serializer_class = SalaryRecordSerializer
    permission_classes = [HasTenantPermission]
    permission_map = {
        "GET": "view_payroll",
        "POST": "process_payroll",
        "PUT": "process_payroll",
        "PATCH": "process_payroll",
        "DELETE": "process_payroll",
    }

    def get_queryset(self):
        return SalaryRecord.objects.filter(tenant=self.request.tenant).order_by("-effective_from")

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)


class AttendanceRecordViewSet(viewsets.ModelViewSet):
    serializer_class = AttendanceRecordSerializer
    permission_classes = [HasTenantPermission]
    permission_map = {
        "GET": "view_attendance",
        "POST": "manage_attendance",
        "PUT": "manage_attendance",
        "PATCH": "manage_attendance",
        "DELETE": "manage_attendance",
    }

    def get_queryset(self):
        return AttendanceRecord.objects.filter(tenant=self.request.tenant).order_by("-attendance_date")

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)


class DocumentRecordViewSet(viewsets.ModelViewSet):
    serializer_class = DocumentRecordSerializer
    permission_classes = [HasTenantPermission]
    permission_map = {
        "GET": "view_employee",
        "POST": "edit_employee",
        "PUT": "edit_employee",
        "PATCH": "edit_employee",
        "DELETE": "delete_employee",
    }

    def get_queryset(self):
        return DocumentRecord.objects.filter(tenant=self.request.tenant).order_by("-created_at")

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant, uploaded_by=self.request.user)


class StatutoryConfigurationViewSet(viewsets.ModelViewSet):
    serializer_class = StatutoryConfigurationSerializer
    permission_classes = [HasTenantPermission]
    required_permission = "manage_company_settings"

    def get_queryset(self):
        return StatutoryConfiguration.objects.filter(tenant=self.request.tenant).order_by("-effective_from")

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)
