from decimal import Decimal
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditService
from apps.employees.models import Employee
from apps.leaves.models import CompOffRequest, LeaveBalance, LeaveRequest, LeaveType
from apps.leaves.serializers import (
    CompOffRequestSerializer,
    LeaveBalanceSerializer,
    LeaveRequestSerializer,
    LeaveTypeSerializer,
)
from apps.leaves.services import LeaveService
from apps.notifications.services import NotificationService
from apps.permissions.services import user_has_permission
from common.exports import csv_download_response
from common.permissions import HasSubscriptionModule, HasTenantPermission, IsTenantUser
from common.referential_integrity import ProtectedDeleteMixin


class LeaveTypeViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    serializer_class = LeaveTypeSerializer
    permission_classes = [HasTenantPermission]
    required_module = "LEAVE"
    protected_relations = [
        ("requests", "leave request(s)"),
        ("balances", "leave balance(s)"),
    ]
    permission_map = {
        "GET": None,
        "POST": "manage_leave",
        "PUT": "manage_leave",
        "PATCH": "manage_leave",
        "DELETE": "manage_leave",
    }

    def get_queryset(self):
        return LeaveType.objects.filter(tenant=self.request.tenant)

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)

    def perform_update(self, serializer):
        lt = serializer.save()
        current_year = timezone.now().year
        LeaveBalance.objects.filter(
            tenant=self.request.tenant, leave_type=lt, year=current_year
        ).update(allocated=lt.annual_quota)


class LeaveBalanceViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = LeaveBalanceSerializer
    permission_classes = [HasTenantPermission]
    required_module = "LEAVE"
    required_permission = "manage_leave"
    filterset_fields = ["employee", "leave_type", "year"]

    def get_queryset(self):
        return LeaveBalance.objects.filter(tenant=self.request.tenant).select_related("employee", "leave_type")

    @action(detail=False, methods=["post"], url_path="allocate-year")
    def allocate_year(self, request):
        year = int(request.data.get("year", timezone.now().year))
        count = LeaveService.allocate_year_balances(request.tenant, year)
        return Response({"success": True, "created_balances": count, "year": year})


class LeaveRequestViewSet(viewsets.ModelViewSet):
    serializer_class = LeaveRequestSerializer
    permission_classes = [HasTenantPermission]
    required_module = "LEAVE"
    action_permission_map = {
        "review": "approve_leave",
        "export_csv": "manage_leave",
    }
    permission_map = {
        "GET": None,
        "POST": None,
        "PATCH": "approve_leave",
        "DELETE": "manage_leave",
    }
    filterset_fields = ["status", "employee", "leave_type"]

    def get_queryset(self):
        qs = LeaveRequest.objects.filter(tenant=self.request.tenant).select_related("employee", "leave_type")
        if user_has_permission(self.request.user, self.request.tenant, "manage_leave") or user_has_permission(
            self.request.user, self.request.tenant, "approve_leave"
        ):
            return qs
        return qs.filter(employee__user=self.request.user)

    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        if not data.get("employee"):
            own_emp = Employee.objects.filter(tenant=request.tenant, user=request.user).first()
            if own_emp:
                data["employee"] = own_emp.id
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        if (
            d["employee"].user_id != request.user.id
            and not user_has_permission(request.user, request.tenant, "manage_leave")
        ):
            return Response(
                {"success": False, "error": {"message": "You can only apply leave for yourself."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        try:
            req = LeaveService.submit_request(
                tenant=request.tenant,
                employee=d["employee"],
                leave_type=d["leave_type"],
                start_date=d["start_date"],
                end_date=d["end_date"],
                is_half_day=d.get("is_half_day", False),
                reason=d["reason"],
                performed_by=request.user,
                request=request,
            )
        except DjangoValidationError as exc:
            return Response({"success": False, "error": {"message": exc.messages[0]}}, status=400)
        return Response({"success": True, "data": LeaveRequestSerializer(req).data}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def review(self, request, pk=None):
        leave_req = self.get_object()
        approve = bool(request.data.get("approve", True))
        rejection_reason = request.data.get("rejection_reason", "")
        try:
            updated = LeaveService.review_request(
                tenant=request.tenant,
                leave_req=leave_req,
                reviewer=request.user,
                approve=approve,
                rejection_reason=rejection_reason,
                request=request,
            )
        except DjangoValidationError as exc:
            return Response({"success": False, "error": {"message": exc.messages[0]}}, status=400)
        return Response({"success": True, "data": LeaveRequestSerializer(updated).data})

    @action(detail=False, methods=["get"], url_path="export-csv")
    def export_csv(self, request):
        headers = [
            "Employee Code", "Employee Name", "Leave Type", "Start Date", "End Date",
            "Total Days", "Half Day", "Status", "Reason",
        ]
        rows = [
            [
                r.employee.employee_code,
                r.employee.full_name,
                r.leave_type.name,
                r.start_date,
                r.end_date,
                r.total_days,
                "Yes" if r.is_half_day else "No",
                r.status,
                r.reason,
            ]
            for r in self.filter_queryset(self.get_queryset())
        ]
        return csv_download_response("leave_report.csv", headers, rows)


class ESSLeaveView(APIView):
    """Self-service leave balances & requests for logged-in employee."""

    permission_classes = [HasSubscriptionModule]
    required_module = "LEAVE"

    def get(self, request):
        emp = Employee.objects.filter(tenant=request.tenant, user=request.user).first()
        if not emp:
            return Response({"success": True, "employee": None, "balances": [], "requests": []})
        year = timezone.now().year
        for lt in LeaveType.objects.filter(tenant=request.tenant, is_active=True):
            LeaveService.get_or_create_balance(request.tenant, emp, lt, year)
        balances = LeaveBalance.objects.filter(tenant=request.tenant, employee=emp, year=year).select_related("leave_type")
        requests = LeaveRequest.objects.filter(tenant=request.tenant, employee=emp).select_related("leave_type")
        return Response(
            {
                "success": True,
                "employee": {"id": emp.id, "full_name": emp.full_name},
                "balances": LeaveBalanceSerializer(balances, many=True).data,
                "requests": LeaveRequestSerializer(requests, many=True).data,
            }
        )

    def post(self, request):
        emp = Employee.objects.filter(tenant=request.tenant, user=request.user).first()
        if not emp:
            return Response({"success": False, "error": {"message": "No linked employee profile."}}, status=404)
        data = {**request.data, "employee": emp.id}
        serializer = LeaveRequestSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        try:
            req = LeaveService.submit_request(
                tenant=request.tenant,
                employee=emp,
                leave_type=d["leave_type"],
                start_date=d["start_date"],
                end_date=d["end_date"],
                is_half_day=d.get("is_half_day", False),
                reason=d["reason"],
                performed_by=request.user,
                request=request,
            )
        except DjangoValidationError as exc:
            return Response({"success": False, "error": {"message": exc.messages[0]}}, status=400)
        return Response({"success": True, "data": LeaveRequestSerializer(req).data}, status=201)


class CompOffRequestViewSet(viewsets.ModelViewSet):
    serializer_class = CompOffRequestSerializer
    permission_classes = [HasTenantPermission]
    required_module = "LEAVE"
    action_permission_map = {"review": "approve_leave"}
    permission_map = {
        "GET": None,
        "POST": None,
        "DELETE": "manage_leave",
    }
    filterset_fields = ["employee", "status"]

    def get_queryset(self):
        qs = CompOffRequest.objects.filter(tenant=self.request.tenant).select_related("employee", "reviewed_by")
        if not user_has_permission(self.request.user, self.request.tenant, "approve_leave"):
            return qs.filter(employee__user=self.request.user)
        return qs

    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        if not data.get("employee"):
            emp = Employee.objects.filter(tenant=request.tenant, user=request.user).first()
            if emp:
                data["employee"] = emp.id
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        emp = serializer.validated_data["employee"]
        if emp.tenant_id != request.tenant.id:
            return Response(
                {"success": False, "error": {"message": "Cross-tenant comp-off request is prohibited."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        comp = serializer.save(tenant=request.tenant)
        AuditService.log(
            action="COMP_OFF_REQUESTED",
            module="Leaves",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=f"{emp.employee_code}:{comp.worked_date}",
            success=True,
        )
        return Response({"success": True, "data": self.get_serializer(comp).data}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def review(self, request, pk=None):
        comp_req = self.get_object()
        if comp_req.status != CompOffRequest.Status.PENDING:
            return Response({"success": False, "error": {"message": "Comp-Off request already reviewed."}}, status=400)
        approve = bool(request.data.get("approve", True))
        with transaction.atomic():
            comp_req.status = CompOffRequest.Status.APPROVED if approve else CompOffRequest.Status.REJECTED
            comp_req.reviewed_by = request.user
            comp_req.reviewed_at = timezone.now()
            comp_req.save(update_fields=["status", "reviewed_by", "reviewed_at", "updated_at"])

            if approve:
                comp_type, _ = LeaveType.objects.get_or_create(
                    tenant=request.tenant,
                    code="COMP",
                    defaults={
                        "name": "Compensatory Off",
                        "annual_quota": Decimal("0.00"),
                        "accrual_type": LeaveType.AccrualType.NONE,
                        "is_paid": True,
                    },
                )
                bal = LeaveService.get_or_create_balance(
                    request.tenant, comp_req.employee, comp_type, comp_req.worked_date.year
                )
                bal.allocated += comp_req.days_credited
                bal.save(update_fields=["allocated", "updated_at"])

            if comp_req.employee.user:
                NotificationService.create_in_app(
                    user=comp_req.employee.user,
                    tenant=request.tenant,
                    title=f"Comp-Off {comp_req.status}",
                    message=f"Your Comp-Off for {comp_req.worked_date} ({comp_req.days_credited}d) was {comp_req.status.lower()}.",
                    category="Alert",
                )
            AuditService.log(
                action="COMP_OFF_" + ("APPROVED" if approve else "REJECTED"),
                module="Leaves",
                user=request.user,
                tenant=request.tenant,
                request=request,
                record_reference=str(comp_req.id),
                success=True,
            )
        return Response({"success": True, "data": self.get_serializer(comp_req).data})
