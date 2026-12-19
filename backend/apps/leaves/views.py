from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.employees.models import Employee
from apps.leaves.models import LeaveBalance, LeaveRequest, LeaveType
from apps.leaves.serializers import (
    LeaveBalanceSerializer,
    LeaveRequestSerializer,
    LeaveTypeSerializer,
)
from apps.leaves.services import LeaveService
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
    }
    permission_map = {
        "GET": None,
        "POST": None,
        "PATCH": "approve_leave",
        "DELETE": "manage_leave",
    }
    filterset_fields = ["status", "employee", "leave_type"]

    def get_queryset(self):
        return LeaveRequest.objects.filter(tenant=self.request.tenant).select_related("employee", "leave_type")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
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
