from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditService
from apps.permissions.services import user_has_permission
from common.exports import csv_download_response

from apps.attendance.models import (
    AttendanceLog,
    AttendanceRegularization,
    EmployeeShiftAssignment,
    Holiday,
    Shift,
    Timesheet,
)
from apps.attendance.serializers import (
    AttendanceLogSerializer,
    AttendanceRegularizationSerializer,
    EmployeeShiftAssignmentSerializer,
    HolidaySerializer,
    ShiftSerializer,
    TimesheetEntrySerializer,
    TimesheetSerializer,
)
from apps.attendance.services import AttendanceService, TimesheetService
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
        qs = AttendanceLog.objects.filter(tenant=self.request.tenant).select_related("employee", "shift")
        if user_has_permission(self.request.user, self.request.tenant, "manage_attendance"):
            return qs
        if user_has_permission(self.request.user, self.request.tenant, "approve_leave"):
            return qs.filter(Q(employee__user=self.request.user) | Q(employee__reporting_manager__user=self.request.user))
        return qs.filter(employee__user=self.request.user)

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

    @action(detail=False, methods=["get"], url_path="export-csv")
    def export_csv(self, request):
        headers = [
            "Date", "Employee Code", "Employee Name", "Shift", "Check In", "Check Out",
            "Work Hours", "Late Minutes", "Source", "Status", "Remarks",
        ]
        rows = [
            [
                log.attendance_date,
                log.employee.employee_code,
                log.employee.full_name,
                log.shift.name if log.shift else "",
                log.check_in.isoformat() if log.check_in else "",
                log.check_out.isoformat() if log.check_out else "",
                log.work_hours,
                log.late_minutes,
                log.source,
                log.status,
                log.remarks,
            ]
            for log in self.filter_queryset(self.get_queryset())
        ]
        return csv_download_response("attendance_report.csv", headers, rows)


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
        qs = AttendanceRegularization.objects.filter(tenant=self.request.tenant).select_related("employee")
        if user_has_permission(self.request.user, self.request.tenant, "manage_attendance"):
            return qs
        return qs.filter(employee__user=self.request.user)

    def perform_create(self, serializer):
        emp = serializer.validated_data["employee"]
        if (
            not user_has_permission(self.request.user, self.request.tenant, "manage_attendance")
            and emp.user_id != self.request.user.id
        ):
            raise PermissionDenied("You may only submit attendance regularization for your own profile.")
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


class ShiftRosterViewSet(viewsets.ViewSet):
    """Weekly employee shift roster matrix and bulk shift assignment."""

    permission_classes = [HasTenantPermission]
    required_module = "ATTENDANCE"
    permission_map = {
        "GET": "manage_attendance",
        "POST": "manage_attendance",
    }

    def list(self, request):
        week_param = request.query_params.get("week_start")
        try:
            start_date = date.fromisoformat(week_param) if week_param else timezone.localdate()
        except ValueError:
            start_date = timezone.localdate()
        if not week_param:
            start_date = start_date - timedelta(days=start_date.weekday())
        days = [start_date + timedelta(days=i) for i in range(7)]
        end_date = days[-1]

        shifts = list(Shift.objects.filter(tenant=request.tenant, is_active=True).order_by("name"))
        default_shift = next((s for s in shifts if s.is_default), None)
        employees = list(
            Employee.objects.filter(tenant=request.tenant)
            .exclude(employment_status__in=["Exited", "Terminated"])
            .select_related("department", "designation")
            .order_by("first_name", "last_name")
        )
        assignments = list(
            EmployeeShiftAssignment.objects.filter(
                tenant=request.tenant,
                is_active=True,
                effective_from__lte=end_date,
            )
            .filter(Q(effective_to__isnull=True) | Q(effective_to__gte=start_date))
            .select_related("shift")
            .order_by("-effective_from", "-id")
        )

        by_emp = {}
        for a in assignments:
            by_emp.setdefault(a.employee_id, []).append(a)

        rows = []
        for emp in employees:
            emp_assigns = by_emp.get(emp.id, [])
            day_cells = []
            for d in days:
                matched = next(
                    (
                        a
                        for a in emp_assigns
                        if a.effective_from <= d and (a.effective_to is None or a.effective_to >= d)
                    ),
                    None,
                )
                active_shift = matched.shift if matched else default_shift
                day_name = d.strftime("%A")
                is_weekly_off = bool(active_shift and day_name in (active_shift.weekly_off_days or []))
                day_cells.append(
                    {
                        "date": d.isoformat(),
                        "day_name": day_name[:3],
                        "shift_id": active_shift.id if active_shift else None,
                        "shift_code": active_shift.code if active_shift else None,
                        "shift_name": active_shift.name if active_shift else None,
                        "is_default": matched is None and active_shift is not None,
                        "is_weekly_off": is_weekly_off,
                    }
                )
            rows.append(
                {
                    "employee_id": emp.id,
                    "employee_code": emp.employee_code,
                    "full_name": emp.full_name,
                    "department": emp.department.name if emp.department else "",
                    "designation": emp.designation.title if emp.designation else "",
                    "days": day_cells,
                }
            )

        return Response(
            {
                "success": True,
                "week_start": start_date.isoformat(),
                "week_end": end_date.isoformat(),
                "days": [{"date": d.isoformat(), "label": d.strftime("%a %d %b")} for d in days],
                "shifts": ShiftSerializer(shifts, many=True).data,
                "roster": rows,
            }
        )

    def create(self, request):
        emp_ids = request.data.get("employee_ids") or []
        shift_id = request.data.get("shift_id")
        eff_from_raw = request.data.get("effective_from")
        eff_to_raw = request.data.get("effective_to") or None

        if not emp_ids or not shift_id or not eff_from_raw:
            return Response(
                {"success": False, "error": {"message": "employee_ids, shift_id, and effective_from are required."}},
                status=400,
            )

        shift = Shift.objects.filter(tenant=request.tenant, pk=shift_id).first()
        if not shift:
            return Response({"success": False, "error": {"message": "Shift not found for this tenant."}}, status=404)

        try:
            eff_from = date.fromisoformat(str(eff_from_raw))
            eff_to = date.fromisoformat(str(eff_to_raw)) if eff_to_raw else None
        except ValueError:
            return Response({"success": False, "error": {"message": "Invalid date format."}}, status=400)

        if eff_to and eff_to < eff_from:
            return Response(
                {"success": False, "error": {"message": "effective_to cannot be before effective_from."}}, status=400
            )

        employees = list(Employee.objects.filter(tenant=request.tenant, pk__in=emp_ids))
        if len(employees) != len(set(emp_ids)):
            return Response(
                {"success": False, "error": {"message": "One or more employees do not belong to your company."}},
                status=status.HTTP_403_FORBIDDEN,
            )

        created_ids = []
        for emp in employees:
            # Deactivate exact overlapping single-day or same-start assignments for clarity
            EmployeeShiftAssignment.objects.filter(
                tenant=request.tenant,
                employee=emp,
                effective_from=eff_from,
                effective_to=eff_to,
                is_active=True,
            ).update(is_active=False)
            assignment = EmployeeShiftAssignment.objects.create(
                tenant=request.tenant,
                employee=emp,
                shift=shift,
                effective_from=eff_from,
                effective_to=eff_to,
                is_active=True,
            )
            created_ids.append(assignment.id)

        AuditService.log(
            action="SHIFT_ROSTER_ASSIGNED",
            module="Attendance",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=f"{shift.code} ({len(created_ids)} employees)",
            success=True,
        )
        return Response(
            {"success": True, "assigned_count": len(created_ids), "assignment_ids": created_ids},
            status=status.HTTP_201_CREATED,
        )


class TimesheetViewSet(viewsets.ModelViewSet):
    """Weekly Timesheet logging and approval for non-biometric employees."""

    serializer_class = TimesheetSerializer
    permission_classes = [HasTenantPermission]
    required_module = "ATTENDANCE"
    action_permission_map = {
        "add_entry": None,
        "remove_entry": None,
        "submit": None,
        "review": "manage_attendance",
        "attendance_modes": "manage_attendance",
    }
    permission_map = {
        "GET": None,
        "POST": None,
        "PATCH": None,
        "DELETE": "manage_attendance",
    }
    filterset_fields = ["employee", "status", "week_start_date"]

    def get_queryset(self):
        qs = (
            Timesheet.objects.filter(tenant=self.request.tenant)
            .select_related("employee", "reviewed_by")
            .prefetch_related("entries")
        )
        if not user_has_permission(self.request.user, self.request.tenant, "manage_attendance"):
            return qs.filter(employee__user=self.request.user)
        return qs

    def create(self, request, *args, **kwargs):
        emp_id = request.data.get("employee")
        if not emp_id:
            emp = Employee.objects.filter(tenant=request.tenant, user=request.user).first()
        else:
            emp = Employee.objects.filter(tenant=request.tenant, pk=emp_id).first()
            if not emp:
                return Response(
                    {"success": False, "error": {"message": "Employee not found for this company."}},
                    status=status.HTTP_403_FORBIDDEN,
                )
            if (
                emp.user_id != request.user.id
                and not user_has_permission(request.user, request.tenant, "manage_attendance")
            ):
                return Response(
                    {"success": False, "error": {"message": "You can only open timesheets for yourself."}},
                    status=status.HTTP_403_FORBIDDEN,
                )
        if not emp:
            return Response({"success": False, "error": {"message": "No linked employee profile."}}, status=400)

        week_raw = request.data.get("week_start_date")
        try:
            wk_date = date.fromisoformat(str(week_raw)) if week_raw else timezone.localdate()
        except ValueError:
            return Response({"success": False, "error": {"message": "Invalid week_start_date."}}, status=400)
        wk_monday = wk_date - timedelta(days=wk_date.weekday())

        try:
            ts = TimesheetService.get_or_create_timesheet(
                tenant=request.tenant,
                employee=emp,
                week_start_date=wk_monday,
                notes=request.data.get("notes", ""),
            )
        except DjangoValidationError as exc:
            return Response({"success": False, "error": {"message": exc.messages[0]}}, status=400)
        return Response({"success": True, "data": TimesheetSerializer(ts).data}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="add-entry")
    def add_entry(self, request, pk=None):
        ts = self.get_object()
        serializer = TimesheetEntrySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        try:
            entry = TimesheetService.add_entry(
                tenant=request.tenant,
                timesheet=ts,
                work_date=d["work_date"],
                project_name=d.get("project_name", "General Work"),
                task_description=d["task_description"],
                hours_worked=d["hours_worked"],
                start_time=d.get("start_time"),
                end_time=d.get("end_time"),
                is_billable=d.get("is_billable", True),
            )
        except (DjangoValidationError, InvalidOperation) as exc:
            msg = exc.messages[0] if hasattr(exc, "messages") else str(exc)
            return Response({"success": False, "error": {"message": msg}}, status=400)
        ts = self.get_queryset().get(pk=ts.pk)
        return Response(
            {
                "success": True,
                "entry": TimesheetEntrySerializer(entry).data,
                "data": TimesheetSerializer(ts).data,
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["delete"], url_path="entries/(?P<entry_id>[^/.]+)")
    def remove_entry(self, request, pk=None, entry_id=None):
        ts = self.get_object()
        try:
            TimesheetService.remove_entry(timesheet=ts, entry_id=int(entry_id))
        except DjangoValidationError as exc:
            return Response({"success": False, "error": {"message": exc.messages[0]}}, status=400)
        ts = self.get_queryset().get(pk=ts.pk)
        return Response({"success": True, "data": TimesheetSerializer(ts).data})

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        ts = self.get_object()
        try:
            updated = TimesheetService.submit_timesheet(
                tenant=request.tenant, timesheet=ts, performed_by=request.user, request=request
            )
        except DjangoValidationError as exc:
            return Response({"success": False, "error": {"message": exc.messages[0]}}, status=400)
        return Response({"success": True, "data": TimesheetSerializer(updated).data})

    @action(detail=True, methods=["post"])
    def review(self, request, pk=None):
        ts = self.get_object()
        approve = bool(request.data.get("approve", True))
        remarks = request.data.get("review_remarks", "")
        try:
            updated = TimesheetService.review_timesheet(
                tenant=request.tenant,
                timesheet=ts,
                reviewer=request.user,
                approve=approve,
                remarks=remarks,
                request=request,
            )
        except DjangoValidationError as exc:
            return Response({"success": False, "error": {"message": exc.messages[0]}}, status=400)
        return Response({"success": True, "data": TimesheetSerializer(updated).data})

    @action(detail=False, methods=["get", "post"], url_path="attendance-modes")
    def attendance_modes(self, request):
        if request.method == "POST":
            emp_id = request.data.get("employee_id")
            biometric_enabled = bool(request.data.get("biometric_enabled", False))
            emp = Employee.objects.filter(tenant=request.tenant, pk=emp_id).first()
            if not emp:
                return Response({"success": False, "error": {"message": "Employee not found."}}, status=404)
            emp.biometric_enabled = biometric_enabled
            emp.save(update_fields=["biometric_enabled", "updated_at"])
            AuditService.log(
                action="EMPLOYEE_ATTENDANCE_MODE_UPDATED",
                module="Attendance",
                user=request.user,
                tenant=request.tenant,
                request=request,
                record_reference=emp.employee_code,
                success=True,
                details={"biometric_enabled": biometric_enabled},
            )
            return Response({"success": True, "employee_id": emp.id, "biometric_enabled": emp.biometric_enabled})

        emps = (
            Employee.objects.filter(tenant=request.tenant)
            .exclude(employment_status__in=["Exited", "Terminated"])
            .select_related("department")
            .order_by("employee_code")
        )
        return Response(
            {
                "success": True,
                "results": [
                    {
                        "id": e.id,
                        "employee_code": e.employee_code,
                        "full_name": e.full_name,
                        "department": e.department.name if e.department else "",
                        "biometric_enabled": e.biometric_enabled,
                    }
                    for e in emps
                ],
            }
        )
