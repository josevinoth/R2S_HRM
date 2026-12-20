import uuid
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework import parsers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditService
from apps.core.models import EmployeeRecord
from apps.employees.models import (
    Department,
    Designation,
    Employee,
    EmployeeDocument,
    EmployeeLifecycleEvent,
    EmployeeOnboardingTask,
)
from apps.employees.serializers import (
    DepartmentSerializer,
    DesignationSerializer,
    EmployeeDetailSerializer,
    EmployeeDocumentSerializer,
    EmployeeLifecycleEventSerializer,
    EmployeeListSerializer,
    EmployeeOnboardingTaskSerializer,
)
from apps.employees.services import EmployeeService
from common.permissions import HasSubscriptionModule, HasTenantPermission, IsTenantUser
from common.referential_integrity import ProtectedDeleteMixin


def _save_with_auto_code(serializer, tenant, prefix: str):
    """Save Department/Designation, auto-generating `<PREFIX>_<0000+id>` when code is blank."""
    with transaction.atomic():
        raw_code = (serializer.validated_data.get("code") or "").strip()
        if raw_code:
            return serializer.save(tenant=tenant, code=raw_code.upper())
        obj = serializer.save(tenant=tenant, code=f"__TMP_{uuid.uuid4().hex[:12]}")
        obj.code = f"{prefix}_{obj.id:04d}"
        obj.save(update_fields=["code", "updated_at"])
        return obj


class DepartmentViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    serializer_class = DepartmentSerializer
    permission_classes = [HasTenantPermission]
    required_module = "CORE_HR"
    protected_relations = [
        ("employees", "employee(s)"),
        ("sub_departments", "sub-department(s)"),
        ("designations", "designation(s)"),
        ("job_postings", "job posting(s)"),
    ]
    permission_map = {
        "GET": None,
        "POST": "manage_company_settings",
        "PUT": "manage_company_settings",
        "PATCH": "manage_company_settings",
        "DELETE": "manage_company_settings",
    }
    search_fields = ["name", "code"]
    filterset_fields = ["is_active"]

    def get_queryset(self):
        return Department.objects.filter(tenant=self.request.tenant).select_related("head_of_department")

    def perform_create(self, serializer):
        _save_with_auto_code(serializer, self.request.tenant, "DEP")

    @transaction.atomic
    def perform_update(self, serializer):
        dept = serializer.save()
        emp_codes = list(dept.employees.values_list("employee_code", flat=True))
        if emp_codes:
            EmployeeRecord.objects.filter(tenant=self.request.tenant, employee_code__in=emp_codes).update(
                department=dept.name
            )
        AuditService.log(
            action="DEPARTMENT_UPDATED",
            module="Organization",
            user=self.request.user,
            tenant=self.request.tenant,
            request=self.request,
            record_reference=dept.code,
            success=True,
            details={"name": dept.name, "downstream_employees_synced": len(emp_codes)},
        )


class DesignationViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    serializer_class = DesignationSerializer
    permission_classes = [HasTenantPermission]
    required_module = "CORE_HR"
    protected_relations = [
        ("employees", "employee(s)"),
        ("job_postings", "job posting(s)"),
    ]
    permission_map = {
        "GET": None,
        "POST": "manage_company_settings",
        "PUT": "manage_company_settings",
        "PATCH": "manage_company_settings",
        "DELETE": "manage_company_settings",
    }
    search_fields = ["title", "code", "level"]
    filterset_fields = ["is_active", "department"]

    def get_queryset(self):
        return Designation.objects.filter(tenant=self.request.tenant).select_related("department")

    def perform_create(self, serializer):
        _save_with_auto_code(serializer, self.request.tenant, "DES")

    @transaction.atomic
    def perform_update(self, serializer):
        desig = serializer.save()
        emp_codes = list(desig.employees.values_list("employee_code", flat=True))
        if emp_codes:
            EmployeeRecord.objects.filter(tenant=self.request.tenant, employee_code__in=emp_codes).update(
                designation=desig.title
            )
        AuditService.log(
            action="DESIGNATION_UPDATED",
            module="Organization",
            user=self.request.user,
            tenant=self.request.tenant,
            request=self.request,
            record_reference=desig.code,
            success=True,
            details={"title": desig.title, "downstream_employees_synced": len(emp_codes)},
        )


class EmployeeViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    permission_classes = [HasTenantPermission]
    required_module = "CORE_HR"
    protected_relations = [
        ("direct_reports", "direct report(s)"),
        ("headed_departments", "headed department(s)"),
        ("payslips", "payslip(s)"),
        ("leave_requests", "leave request(s)"),
        ("att_logs", "attendance log(s)"),
        ("expense_claims", "expense claim(s)"),
    ]
    permission_map = {
        "GET": "view_employee",
        "POST": "add_employee",
        "PUT": "edit_employee",
        "PATCH": "edit_employee",
        "DELETE": "delete_employee",
    }
    search_fields = ["employee_code", "first_name", "last_name", "email", "phone"]
    filterset_fields = ["department", "designation", "branch", "employment_status", "employment_type"]

    def get_queryset(self):
        return (
            Employee.objects.filter(tenant=self.request.tenant)
            .select_related("department", "designation", "reporting_manager", "branch")
            .order_by("employee_code")
        )

    def get_serializer_class(self):
        if self.action == "list":
            return EmployeeListSerializer
        return EmployeeDetailSerializer

    def create(self, request, *args, **kwargs):
        serializer = EmployeeDetailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            emp = EmployeeService.create_employee(
                tenant=request.tenant,
                validated_data=serializer.validated_data,
                performed_by=request.user,
                request=request,
            )
        except DjangoValidationError as exc:
            return Response(
                {"success": False, "error": {"message": exc.messages[0] if exc.messages else str(exc)}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {"success": True, "data": EmployeeDetailSerializer(emp).data},
            status=status.HTTP_201_CREATED,
        )

    @transaction.atomic
    def perform_update(self, serializer):
        emp = serializer.save()
        if emp.user_id:
            user = emp.user
            user.first_name = emp.first_name
            user.last_name = emp.last_name
            user.phone = emp.phone
            user.save(update_fields=["first_name", "last_name", "phone", "updated_at"])
        EmployeeService.sync_user_access_for_status(
            tenant=self.request.tenant,
            employee=emp,
            performed_by=self.request.user,
            request=self.request,
        )
        EmployeeRecord.objects.filter(
            tenant=self.request.tenant, employee_code=emp.employee_code
        ).update(
            first_name=emp.first_name,
            last_name=emp.last_name,
            email=emp.email,
            department=emp.department.name if emp.department else "",
            designation=emp.designation.title if emp.designation else "",
        )
        AuditService.log(
            action="EMPLOYEE_UPDATED",
            module="Employees",
            user=self.request.user,
            tenant=self.request.tenant,
            request=self.request,
            record_reference=emp.employee_code,
            success=True,
        )

    @action(detail=False, methods=["get"])
    def summary(self, request):
        qs = self.get_queryset()
        return Response(
            {
                "success": True,
                "data": {
                    "total": qs.count(),
                    "active": qs.filter(employment_status=Employee.EmploymentStatus.ACTIVE).count(),
                    "onboarding": qs.filter(employment_status=Employee.EmploymentStatus.ONBOARDING).count(),
                    "probation": qs.filter(employment_status=Employee.EmploymentStatus.PROBATION).count(),
                    "notice_period": qs.filter(employment_status=Employee.EmploymentStatus.NOTICE_PERIOD).count(),
                    "employee_limit": request.tenant.employee_limit,
                },
            }
        )

    @action(detail=False, methods=["get"], url_path="org-chart")
    def org_chart(self, request):
        tree = EmployeeService.build_org_chart(request.tenant)
        return Response({"success": True, "data": tree})

    @action(detail=False, methods=["post"], url_path="bulk-import")
    def bulk_import(self, request):
        csv_text = request.data.get("csv_content", "")
        if not csv_text and "file" in request.FILES:
            csv_text = request.FILES["file"].read().decode("utf-8-sig")
        if not csv_text:
            return Response(
                {"success": False, "error": {"message": "Provide csv_content or a CSV file."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            res = EmployeeService.bulk_import_csv(
                tenant=request.tenant,
                csv_text=csv_text,
                performed_by=request.user,
                request=request,
            )
            return Response({"success": True, **res}, status=status.HTTP_201_CREATED)
        except DjangoValidationError as exc:
            return Response(
                {"success": False, "error": {"message": "Bulk import failed", "details": exc.message_dict if hasattr(exc, "message_dict") else exc.messages}},
                status=status.HTTP_400_BAD_REQUEST,
            )

    @action(detail=True, methods=["get", "post"])
    def onboarding(self, request, pk=None):
        emp = self.get_object()
        if request.method == "GET":
            tasks = emp.onboarding_tasks.all()
            return Response({"success": True, "results": EmployeeOnboardingTaskSerializer(tasks, many=True).data})
        serializer = EmployeeOnboardingTaskSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        task = serializer.save(tenant=request.tenant, employee=emp)
        return Response({"success": True, "data": EmployeeOnboardingTaskSerializer(task).data}, status=201)

    @action(detail=True, methods=["patch"], url_path="onboarding/(?P<task_id>[^/.]+)")
    def toggle_onboarding_task(self, request, pk=None, task_id=None):
        emp = self.get_object()
        task = EmployeeOnboardingTask.objects.filter(tenant=request.tenant, employee=emp, pk=task_id).first()
        if not task:
            return Response({"success": False, "error": {"message": "Task not found."}}, status=404)
        is_completed = request.data.get("is_completed", not task.is_completed)
        task.is_completed = bool(is_completed)
        task.completed_at = timezone.now() if task.is_completed else None
        task.save(update_fields=["is_completed", "completed_at", "updated_at"])
        return Response({"success": True, "data": EmployeeOnboardingTaskSerializer(task).data})

    @action(detail=True, methods=["get", "post"])
    def lifecycle(self, request, pk=None):
        emp = self.get_object()
        if request.method == "GET":
            events = emp.lifecycle_events.all()
            return Response({"success": True, "results": EmployeeLifecycleEventSerializer(events, many=True).data})

        serializer = EmployeeLifecycleEventSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        event = serializer.save(tenant=request.tenant, employee=emp, recorded_by=request.user)

        if event.event_type == EmployeeLifecycleEvent.EventType.CONFIRMED:
            emp.employment_status = Employee.EmploymentStatus.ACTIVE
            emp.confirmation_date = event.effective_date
            emp.save(update_fields=["employment_status", "confirmation_date", "updated_at"])
        elif event.event_type in (
            EmployeeLifecycleEvent.EventType.RESIGNED,
            EmployeeLifecycleEvent.EventType.TERMINATED,
        ):
            emp.employment_status = (
                Employee.EmploymentStatus.NOTICE_PERIOD
                if event.event_type == EmployeeLifecycleEvent.EventType.RESIGNED
                else Employee.EmploymentStatus.TERMINATED
            )
            emp.exit_date = event.effective_date
            emp.exit_reason = event.remarks
            emp.save(update_fields=["employment_status", "exit_date", "exit_reason", "updated_at"])
            EmployeeService.sync_user_access_for_status(
                tenant=request.tenant,
                employee=emp,
                performed_by=request.user,
                request=request,
            )

        AuditService.log(
            action=f"EMPLOYEE_{event.event_type.upper().replace(' ', '_')}",
            module="Employees",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=emp.employee_code,
            success=True,
        )
        return Response({"success": True, "data": EmployeeLifecycleEventSerializer(event).data}, status=201)

    @action(detail=True, methods=["post"], url_path="create-ess-account")
    def create_ess_account(self, request, pk=None):
        from apps.accounts.models import AccountToken

        emp = self.get_object()
        password = (request.data.get("password") or "").strip()
        user = EmployeeService.provision_ess_account(
            tenant=request.tenant,
            employee=emp,
            password=password,
            performed_by=request.user,
            request=request,
        )
        activation_url = None
        if user.status == "Pending":
            tok = (
                AccountToken.objects.filter(
                    user=user, token_type=AccountToken.TokenType.ACTIVATION, used_at__isnull=True
                )
                .order_by("-created_at")
                .first()
            )
            if tok:
                activation_url = f"/activate-account?token={tok.token}"
        return Response(
            {
                "success": True,
                "user_id": user.id,
                "email": user.email,
                "status": user.status,
                "activation_url": activation_url,
            }
        )


class EmployeeDocumentViewSet(viewsets.ModelViewSet):
    serializer_class = EmployeeDocumentSerializer
    permission_classes = [HasTenantPermission]
    required_module = "CORE_HR"
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]
    permission_map = {
        "GET": "view_employee",
        "POST": "edit_employee",
        "PATCH": "edit_employee",
        "DELETE": "delete_employee",
    }
    filterset_fields = ["employee", "category", "is_verified"]

    def get_queryset(self):
        return EmployeeDocument.objects.filter(tenant=self.request.tenant).select_related("uploaded_by", "verified_by")

    def perform_create(self, serializer):
        uploaded_file = self.request.FILES.get("file")
        extra = {"tenant": self.request.tenant, "uploaded_by": self.request.user}
        if uploaded_file:
            extra["file_name"] = uploaded_file.name
            extra["file_size"] = uploaded_file.size
        doc = serializer.save(**extra)
        AuditService.log(
            action="EMPLOYEE_DOCUMENT_UPLOADED",
            module="Documents",
            user=self.request.user,
            tenant=self.request.tenant,
            request=self.request,
            record_reference=str(doc.id),
            success=True,
            details={"category": doc.category, "title": doc.title},
        )

    @action(detail=True, methods=["post"])
    def verify(self, request, pk=None):
        doc = self.get_object()
        doc.is_verified = True
        doc.verified_by = request.user
        doc.save(update_fields=["is_verified", "verified_by", "updated_at"])
        return Response({"success": True, "data": EmployeeDocumentSerializer(doc).data})


class ESSProfileView(APIView):
    """Employee Self-Service (ESS) endpoint for the logged-in employee."""

    permission_classes = [HasSubscriptionModule]
    required_module = "CORE_HR"

    def get(self, request):
        emp = (
            Employee.objects.filter(tenant=request.tenant, user=request.user)
            .select_related("department", "designation", "reporting_manager", "branch")
            .first()
        )
        if not emp:
            return Response(
                {"success": True, "employee": None, "message": "No employee profile linked to this user."}
            )
        tasks = emp.onboarding_tasks.all()
        docs = emp.documents.all()
        return Response(
            {
                "success": True,
                "employee": EmployeeDetailSerializer(emp).data,
                "onboarding_tasks": EmployeeOnboardingTaskSerializer(tasks, many=True).data,
                "documents": EmployeeDocumentSerializer(docs, many=True).data,
            }
        )

    def patch(self, request):
        emp = Employee.objects.filter(tenant=request.tenant, user=request.user).first()
        if not emp:
            return Response({"success": False, "error": {"message": "No linked employee profile."}}, status=404)
        allowed = {
            "phone", "personal_email", "current_address", "permanent_address",
            "city", "state", "pincode", "emergency_contact_name",
            "emergency_contact_phone", "emergency_contact_relation",
        }
        filtered = {k: v for k, v in request.data.items() if k in allowed}
        serializer = EmployeeDetailSerializer(emp, data=filtered, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"success": True, "employee": serializer.data})
