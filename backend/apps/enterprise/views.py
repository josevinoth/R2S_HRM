from decimal import Decimal
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.audit.services import AuditService, get_client_ip
from apps.employees.models import Employee
from apps.enterprise.models import (
    Announcement,
    Asset,
    CompanyPolicy,
    ExitRequest,
    PolicyAcknowledgement,
)
from apps.enterprise.serializers import (
    AnnouncementSerializer,
    AssetSerializer,
    CompanyPolicySerializer,
    ExitRequestSerializer,
    PolicyAcknowledgementSerializer,
)
from apps.enterprise.services import ExitService
from common.permissions import HasTenantPermission
from common.referential_integrity import ProtectedDeleteMixin


class AssetViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    serializer_class = AssetSerializer
    permission_classes = [HasTenantPermission]
    required_module = "ASSETS"
    action_permission_map = {
        "assign": "edit_employee",
        "return_asset": "edit_employee",
    }
    permission_map = {
        "GET": None,
        "POST": "edit_employee",
        "PATCH": "edit_employee",
        "DELETE": "delete_employee",
    }
    filterset_fields = ["category", "status", "assigned_to"]
    search_fields = ["asset_tag", "name", "make", "model_name", "serial_number"]

    def get_downstream_blockers(self, instance):
        if instance.status == Asset.Status.ASSIGNED and instance.assigned_to_id:
            return [f"1 assigned employee ({instance.assigned_to.full_name})"]
        return []

    def get_queryset(self):
        return Asset.objects.filter(tenant=self.request.tenant).select_related("assigned_to")

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)

    @action(detail=True, methods=["post"])
    def assign(self, request, pk=None):
        asset = self.get_object()
        emp_id = request.data.get("employee_id")
        emp = Employee.objects.filter(tenant=self.request.tenant, pk=emp_id).first()
        if not emp:
            return Response({"success": False, "error": {"message": "Employee not found."}}, status=404)
        asset.assigned_to = emp
        asset.assigned_date = timezone.now().date()
        asset.status = Asset.Status.ASSIGNED
        asset.save(update_fields=["assigned_to", "assigned_date", "status", "updated_at"])
        AuditService.log(
            action="ASSET_ASSIGNED",
            module="Assets",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=asset.asset_tag,
            success=True,
            details={"employee": emp.employee_code},
        )
        return Response({"success": True, "data": AssetSerializer(asset).data})

    @action(detail=True, methods=["post"], url_path="return-asset")
    def return_asset(self, request, pk=None):
        asset = self.get_object()
        asset.assigned_to = None
        asset.assigned_date = None
        asset.status = Asset.Status.AVAILABLE
        asset.save(update_fields=["assigned_to", "assigned_date", "status", "updated_at"])
        AuditService.log(
            action="ASSET_RETURNED",
            module="Assets",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=asset.asset_tag,
            success=True,
        )
        return Response({"success": True, "data": AssetSerializer(asset).data})


class ExitRequestViewSet(viewsets.ModelViewSet):
    serializer_class = ExitRequestSerializer
    permission_classes = [HasTenantPermission]
    required_module = "OFFBOARDING"
    action_permission_map = {"settle": "approve_payroll"}
    permission_map = {
        "GET": None,
        "POST": None,
        "PATCH": "edit_employee",
    }
    filterset_fields = ["status", "employee"]

    def get_queryset(self):
        return ExitRequest.objects.filter(tenant=self.request.tenant).select_related("employee")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        try:
            exit_req = ExitService.submit_resignation(
                tenant=request.tenant,
                employee=d["employee"],
                resignation_date=d["resignation_date"],
                last_working_day=d["last_working_day"],
                notice_period_days=d.get("notice_period_days", 30),
                reason=d["reason"],
                performed_by=request.user,
                request=request,
            )
        except DjangoValidationError as exc:
            return Response({"success": False, "error": {"message": exc.messages[0]}}, status=400)
        return Response({"success": True, "data": ExitRequestSerializer(exit_req).data}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def settle(self, request, pk=None):
        exit_req = self.get_object()
        try:
            settled = ExitService.approve_and_settle(
                tenant=request.tenant,
                exit_req=exit_req,
                reviewer=request.user,
                gratuity_amount=Decimal(str(request.data.get("gratuity_amount", "0.00"))),
                deductions_amount=Decimal(str(request.data.get("deductions_amount", "0.00"))),
                settlement_remarks=request.data.get("settlement_remarks", ""),
                request=request,
            )
        except DjangoValidationError as exc:
            return Response({"success": False, "error": {"message": exc.messages[0]}}, status=400)
        return Response({"success": True, "data": ExitRequestSerializer(settled).data})


class AnnouncementViewSet(viewsets.ModelViewSet):
    serializer_class = AnnouncementSerializer
    permission_classes = [HasTenantPermission]
    required_module = "CORE_HR"
    permission_map = {
        "GET": None,
        "POST": "manage_company_settings",
        "PATCH": "manage_company_settings",
        "DELETE": "manage_company_settings",
    }

    def get_queryset(self):
        return Announcement.objects.filter(tenant=self.request.tenant).select_related("published_by")

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant, published_by=self.request.user)


class CompanyPolicyViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    serializer_class = CompanyPolicySerializer
    permission_classes = [HasTenantPermission]
    required_module = "CORE_HR"
    protected_relations = [("acknowledgements", "employee acknowledgement(s)")]
    action_permission_map = {"acknowledge": None}
    permission_map = {
        "GET": None,
        "POST": "manage_company_settings",
        "PATCH": "manage_company_settings",
        "DELETE": "manage_company_settings",
    }

    def get_queryset(self):
        return CompanyPolicy.objects.filter(tenant=self.request.tenant)

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)

    @action(detail=True, methods=["post"])
    def acknowledge(self, request, pk=None):
        policy = self.get_object()
        emp = Employee.objects.filter(tenant=request.tenant, user=request.user).first()
        if not emp:
            emp_id = request.data.get("employee_id")
            emp = Employee.objects.filter(tenant=request.tenant, pk=emp_id).first() if emp_id else None
        if not emp:
            return Response({"success": False, "error": {"message": "No employee profile linked to acknowledge."}}, status=400)
        ack, _ = PolicyAcknowledgement.objects.get_or_create(
            tenant=request.tenant,
            policy=policy,
            employee=emp,
            defaults={"ip_address": get_client_ip(request)},
        )
        return Response({"success": True, "data": PolicyAcknowledgementSerializer(ack).data})
