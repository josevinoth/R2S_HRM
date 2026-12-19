from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.attendance.models import (
    AttendanceLog,
    AttendanceRegularization,
    EmployeeShiftAssignment,
    Holiday,
    Shift,
)
from apps.attendance.serializers import (
    AttendanceLogSerializer,
    AttendanceRegularizationSerializer,
    EmployeeShiftAssignmentSerializer,
    HolidaySerializer,
    ShiftSerializer,
)
from apps.attendance.services import AttendanceService
from apps.employees.models import Employee
from common.permissions import HasSubscriptionModule, HasTenantPermission, IsTenantUser
from common.referential_integrity import ProtectedDeleteMixin


class ShiftViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    serializer_class = ShiftSerializer
    permission_classes = [HasTenantPermission]
    required_module = "ATTENDANCE"
    protected_relations = [
        ("assignments", "employee shift assignment(s)"),
        ("attendancelog_set", "attendance log(s)"),
    ]
    permission_map = {
        "GET": None,
        "POST": "manage_attendance",
        "PUT": "manage_attendance",
        "PATCH": "manage_attendance",
        "DELETE": "manage_attendance",
    }

    def get_queryset(self):
        return Shift.objects.filter(tenant=self.request.tenant)

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)


class ShiftAssignmentViewSet(viewsets.ModelViewSet):
    serializer_class = EmployeeShiftAssignmentSerializer
    permission_classes = [HasTenantPermission]
    required_module = "ATTENDANCE"
    permission_map = {
        "GET": "view_attendance",
        "POST": "manage_attendance",
        "PATCH": "manage_attendance",
        "DELETE": "manage_attendance",
    }

    def get_queryset(self):
        return EmployeeShiftAssignment.objects.filter(tenant=self.request.tenant).select_related("employee", "shift")

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)


class HolidayViewSet(viewsets.ModelViewSet):
    serializer_class = HolidaySerializer
    permission_classes = [HasTenantPermission]
    required_module = "ATTENDANCE"
    permission_map = {
        "GET": None,
        "POST": "manage_company_settings",
        "PATCH": "manage_company_settings",
        "DELETE": "manage_company_settings",
    }

    def get_queryset(self):
        return Holiday.objects.filter(tenant=self.request.tenant).select_related("branch")

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)


class AttendanceLogViewSet(viewsets.ModelViewSet):
    serializer_class = AttendanceLogSerializer
    permission_classes = [HasTenantPermission]
    required_module = "ATTENDANCE"
    permission_map = {
        "GET": "view_attendance",
        "POST": "manage_attendance",
        "PATCH": "manage_attendance",
        "DELETE": "manage_attendance",
    }
    filterset_fields = ["employee", "attendance_date", "status", "is_late"]
    search_fields = ["employee__first_name", "employee__last_name", "employee__employee_code"]

    def get_queryset(self):
        return AttendanceLog.objects.filter(tenant=self.request.tenant).select_related("employee", "shift")

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)

    @action(detail=False, methods=["get"])
    def summary(self, request):
        today = timezone.localtime().date()
        qs = self.get_queryset().filter(attendance_date=today)
        return Response(
            {
                "success": True,
                "data": {
                    "date": today,
                    "present": qs.filter(status=AttendanceLog.Status.PRESENT).count(),
                    "late": qs.filter(status=AttendanceLog.Status.LATE).count(),
                    "half_day": qs.filter(status=AttendanceLog.Status.HALF_DAY).count(),
                    "total_checked_in": qs.count(),
                },
            }
        )


class AttendanceRegularizationViewSet(viewsets.ModelViewSet):
    serializer_class = AttendanceRegularizationSerializer
    permission_classes = [HasTenantPermission]
    required_module = "ATTENDANCE"
    action_permission_map = {
        "review": "manage_attendance",
    }
    permission_map = {
        "GET": "view_attendance",
        "POST": None,
        "PATCH": "manage_attendance",
    }
    filterset_fields = ["status", "employee"]

    def get_queryset(self):
        return AttendanceRegularization.objects.filter(tenant=self.request.tenant).select_related("employee")

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)

    @action(detail=True, methods=["post"])
    def review(self, request, pk=None):
        reg = self.get_object()
        approve = bool(request.data.get("approve", True))
        remarks = request.data.get("review_remarks", "")
        try:
            updated = AttendanceService.review_regularization(
                tenant=request.tenant,
                reg=reg,
                reviewer=request.user,
                approve=approve,
                remarks=remarks,
                request=request,
            )
        except DjangoValidationError as exc:
            return Response({"success": False, "error": {"message": exc.messages[0]}}, status=400)
        return Response({"success": True, "data": AttendanceRegularizationSerializer(updated).data})


class ESSAttendanceView(APIView):
    """Self-service daily punch-in, punch-out, and attendance log for logged-in employee."""

    permission_classes = [HasSubscriptionModule]
    required_module = "ATTENDANCE"

    def _get_employee(self, request):
        return Employee.objects.filter(tenant=request.tenant, user=request.user).first()

    def get(self, request):
        emp = self._get_employee(request)
        if not emp:
            return Response({"success": True, "employee": None, "today": None, "logs": []})
        today = timezone.localtime().date()
        logs = AttendanceLog.objects.filter(tenant=request.tenant, employee=emp).order_by("-attendance_date")[:30]
        today_log = AttendanceLog.objects.filter(tenant=request.tenant, employee=emp, attendance_date=today).first()
        return Response(
            {
                "success": True,
                "employee": {"id": emp.id, "employee_code": emp.employee_code, "full_name": emp.full_name},
                "today": AttendanceLogSerializer(today_log).data if today_log else None,
                "logs": AttendanceLogSerializer(logs, many=True).data,
            }
        )

    def post(self, request):
        emp = self._get_employee(request)
        if not emp:
            return Response({"success": False, "error": {"message": "No linked employee profile."}}, status=404)

        action_type = request.data.get("action", "punch_in")
        try:
            if action_type == "punch_out":
                log = AttendanceService.punch_out(
                    tenant=request.tenant, employee=emp, performed_by=request.user, request=request
                )
            else:
                log = AttendanceService.punch_in(
                    tenant=request.tenant,
                    employee=emp,
                    source=request.data.get("source", AttendanceLog.Source.WEB),
                    latitude=request.data.get("latitude"),
                    longitude=request.data.get("longitude"),
                    performed_by=request.user,
                    request=request,
                )
        except DjangoValidationError as exc:
            return Response({"success": False, "error": {"message": exc.messages[0]}}, status=400)
        return Response({"success": True, "data": AttendanceLogSerializer(log).data})
