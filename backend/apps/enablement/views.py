from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.audit.services import AuditService, get_client_ip
from apps.employees.models import Employee
from apps.enablement.models import EmployeeTraining, HRLetterRequest, TrainingCourse
from apps.enablement.serializers import (
    EmployeeTrainingSerializer,
    HRLetterRequestSerializer,
    TrainingCourseSerializer,
)
from apps.permissions.services import user_has_permission
from common.permissions import HasTenantPermission
from common.referential_integrity import ProtectedDeleteMixin


class TrainingCourseViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    serializer_class = TrainingCourseSerializer
    permission_classes = [HasTenantPermission]
    required_module = "LEARNING"
    protected_relations = [("enrollments", "employee training enrollment(s)")]
    permission_map = {
        "GET": None,
        "POST": "manage_company_settings",
        "PUT": "manage_company_settings",
        "PATCH": "manage_company_settings",
        "DELETE": "manage_company_settings",
    }
    filterset_fields = ["category", "delivery_mode", "is_mandatory", "is_active"]
    search_fields = ["code", "title", "instructor", "certification_name"]

    def get_queryset(self):
        return TrainingCourse.objects.filter(tenant=self.request.tenant)

    def perform_create(self, serializer):
        course = serializer.save(tenant=self.request.tenant)
        AuditService.log(
            action="TRAINING_COURSE_CREATED",
            module="Learning",
            user=self.request.user,
            tenant=self.request.tenant,
            request=self.request,
            record_reference=course.code,
            success=True,
        )


class EmployeeTrainingViewSet(viewsets.ModelViewSet):
    serializer_class = EmployeeTrainingSerializer
    permission_classes = [HasTenantPermission]
    required_module = "LEARNING"
    action_permission_map = {"update_progress": None}
    permission_map = {
        "GET": None,
        "POST": "edit_employee",
        "PATCH": None,
        "DELETE": "edit_employee",
    }
    filterset_fields = ["course", "employee", "status"]

    def get_queryset(self):
        qs = EmployeeTraining.objects.filter(tenant=self.request.tenant).select_related("course", "employee")
        if not user_has_permission(self.request.user, self.request.tenant, "edit_employee"):
            return qs.filter(employee__user=self.request.user)
        return qs

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        course = serializer.validated_data["course"]
        employee = serializer.validated_data["employee"]
        if course.tenant_id != request.tenant.id or employee.tenant_id != request.tenant.id:
            return Response(
                {"success": False, "error": {"message": "Cross-tenant training enrollment is prohibited."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        enrollment = serializer.save(tenant=request.tenant)
        AuditService.log(
            action="TRAINING_ENROLLED",
            module="Learning",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=f"{employee.employee_code}:{course.code}",
            success=True,
        )
        return Response({"success": True, "data": self.get_serializer(enrollment).data}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="update-progress")
    def update_progress(self, request, pk=None):
        enrollment = self.get_object()
        try:
            progress = int(request.data.get("progress_percent", enrollment.progress_percent))
        except (TypeError, ValueError):
            return Response({"success": False, "error": {"message": "Invalid progress_percent."}}, status=400)
        progress = max(0, min(100, progress))
        enrollment.progress_percent = progress
        if "score_percent" in request.data and request.data["score_percent"] not in (None, ""):
            enrollment.score_percent = request.data["score_percent"]
        if "notes" in request.data:
            enrollment.notes = request.data["notes"]

        if progress >= 100:
            enrollment.status = "Completed"
            enrollment.completed_at = enrollment.completed_at or timezone.localdate()
            if not enrollment.certificate_number:
                enrollment.certificate_number = f"R2S-CERT-{request.tenant.id}-{enrollment.id:05d}"
        elif progress > 0:
            enrollment.status = "In Progress"
        enrollment.save()

        AuditService.log(
            action="TRAINING_PROGRESS_UPDATED",
            module="Learning",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=f"{enrollment.employee.employee_code}:{enrollment.course.code}",
            success=True,
            details={"progress": progress, "status": enrollment.status},
        )
        return Response({"success": True, "data": self.get_serializer(enrollment).data})


class HRLetterRequestViewSet(viewsets.ModelViewSet):
    serializer_class = HRLetterRequestSerializer
    permission_classes = [HasTenantPermission]
    required_module = "CORE_HR"
    action_permission_map = {
        "issue": "edit_employee",
        "reject": "edit_employee",
    }
    permission_map = {
        "GET": None,
        "POST": None,
        "PATCH": "edit_employee",
        "DELETE": "edit_employee",
    }
    filterset_fields = ["letter_type", "status", "employee"]
    search_fields = ["request_number", "purpose", "employee__first_name", "employee__last_name"]

    def get_queryset(self):
        qs = HRLetterRequest.objects.filter(tenant=self.request.tenant).select_related(
            "employee", "employee__department", "employee__designation", "reviewed_by"
        )
        if not user_has_permission(self.request.user, self.request.tenant, "edit_employee"):
            return qs.filter(employee__user=self.request.user)
        return qs

    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        if not data.get("employee"):
            linked_emp = Employee.objects.filter(tenant=request.tenant, user=request.user).first()
            if linked_emp:
                data["employee"] = linked_emp.id
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        emp = serializer.validated_data["employee"]
        if emp.tenant_id != request.tenant.id:
            return Response(
                {"success": False, "error": {"message": "Cross-tenant letter request is prohibited."}},
                status=status.HTTP_403_FORBIDDEN,
            )

        count = HRLetterRequest.objects.filter(tenant=request.tenant).count() + 1
        req_num = f"LTR-{timezone.localdate().strftime('%Y%m')}-{count:04d}"
        req_obj = serializer.save(tenant=request.tenant, request_number=req_num)
        AuditService.log(
            action="HR_LETTER_REQUESTED",
            module="HR Letters",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=req_num,
            success=True,
        )
        return Response({"success": True, "data": self.get_serializer(req_obj).data}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def issue(self, request, pk=None):
        letter_req = self.get_object()
        if letter_req.status == "Rejected":
            return Response({"success": False, "error": {"message": "Cannot issue a rejected request."}}, status=400)
        emp = letter_req.employee
        tenant = request.tenant
        today = timezone.localdate()
        desig = emp.designation.title if emp.designation else "Employee"
        dept = emp.department.name if emp.department else "General"
        doj = emp.date_of_joining.isoformat() if emp.date_of_joining else "N/A"
        addr = tenant.registered_address or f"{tenant.city}, {tenant.state}, {tenant.country}".strip(", ")

        rendered = (
            f"{tenant.legal_company_name or tenant.company_name}\n"
            f"{addr}\n"
            f"Ref: {letter_req.request_number} | Date: {today.isoformat()}\n\n"
            f"{letter_req.addressed_to or 'To Whomsoever It May Concern'},\n\n"
            f"Subject: {letter_req.letter_type}\n\n"
            f"This is to certify that {emp.full_name} (Employee Code: {emp.employee_code}) "
            f"is employed with {tenant.company_name} as {desig} in the {dept} department "
            f"since {doj} (Employment Status: {emp.employment_status}).\n\n"
            f"This letter is issued upon the employee's request for: {letter_req.purpose}.\n\n"
            f"For {tenant.company_name},\n"
            f"Authorized Signatory (HR Department)\n"
            f"Issued by: {request.user.email} | IP: {get_client_ip(request) or 'System'}"
        )
        letter_req.status = "Issued"
        letter_req.reviewed_by = request.user
        letter_req.reviewed_at = timezone.now()
        letter_req.issued_date = today
        letter_req.remarks = request.data.get("remarks", letter_req.remarks)
        letter_req.letter_content = rendered
        letter_req.save()

        AuditService.log(
            action="HR_LETTER_ISSUED",
            module="HR Letters",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=letter_req.request_number,
            success=True,
        )
        return Response({"success": True, "data": self.get_serializer(letter_req).data})

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        letter_req = self.get_object()
        letter_req.status = "Rejected"
        letter_req.reviewed_by = request.user
        letter_req.reviewed_at = timezone.now()
        letter_req.remarks = request.data.get("remarks", "Request declined by HR.")
        letter_req.save()
        AuditService.log(
            action="HR_LETTER_REJECTED",
            module="HR Letters",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=letter_req.request_number,
            success=True,
        )
        return Response({"success": True, "data": self.get_serializer(letter_req).data})
