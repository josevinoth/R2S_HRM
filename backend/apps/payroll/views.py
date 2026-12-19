from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.models import StatutoryConfiguration
from apps.core.serializers import StatutoryConfigurationSerializer
from apps.employees.models import Employee
from apps.payroll.models import (
    EmployeeCompensation,
    PayrollRun,
    Payslip,
    TaxDeclaration,
)
from apps.payroll.serializers import (
    EmployeeCompensationSerializer,
    PayrollRunSerializer,
    PayslipSerializer,
    TaxDeclarationSerializer,
)
from apps.payroll.services import PayrollService
from common.permissions import HasSubscriptionModule, HasTenantPermission, IsTenantUser


class EmployeeCompensationViewSet(viewsets.ModelViewSet):
    serializer_class = EmployeeCompensationSerializer
    permission_classes = [HasTenantPermission]
    required_module = "PAYROLL"
    permission_map = {
        "GET": "view_payroll",
        "POST": "process_payroll",
        "PUT": "process_payroll",
        "PATCH": "process_payroll",
        "DELETE": "process_payroll",
    }
    filterset_fields = ["employee", "tax_regime", "work_state", "is_active"]

    def get_queryset(self):
        return EmployeeCompensation.objects.filter(tenant=self.request.tenant).select_related("employee")

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)


class TaxDeclarationViewSet(viewsets.ModelViewSet):
    serializer_class = TaxDeclarationSerializer
    permission_classes = [HasTenantPermission]
    required_module = "PAYROLL"
    permission_map = {
        "GET": "view_payroll",
        "POST": "process_payroll",
        "PATCH": "process_payroll",
    }
    filterset_fields = ["employee", "financial_year", "status"]

    def get_queryset(self):
        return TaxDeclaration.objects.filter(tenant=self.request.tenant).select_related("employee")

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)


class PayrollStatutoryViewSet(viewsets.ModelViewSet):
    serializer_class = StatutoryConfigurationSerializer
    permission_classes = [HasTenantPermission]
    required_module = "PAYROLL"
    action_permission_map = {"seed_defaults": "process_payroll"}
    permission_map = {
        "GET": "view_payroll",
        "POST": "process_payroll",
        "PUT": "process_payroll",
        "PATCH": "process_payroll",
        "DELETE": "process_payroll",
    }
    filterset_fields = ["statutory_type", "state", "financial_year", "is_active"]

    def get_queryset(self):
        return StatutoryConfiguration.objects.filter(tenant=self.request.tenant).order_by(
            "statutory_type", "state", "-effective_from"
        )

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)

    @action(detail=False, methods=["post"], url_path="seed-defaults")
    def seed_defaults(self, request):
        fy = request.data.get("financial_year", "2026-2027")
        created = PayrollService.seed_indian_statutory_defaults(request.tenant, financial_year=fy)
        return Response({"success": True, "created_rules": created, "financial_year": fy})


class PayrollRunViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = PayrollRunSerializer
    permission_classes = [HasTenantPermission]
    required_module = "PAYROLL"
    action_permission_map = {
        "process": "process_payroll",
        "approve": "approve_payroll",
        "mark_paid": "approve_payroll",
        "payslips": "view_payroll",
        "statutory_report": "view_payroll",
    }
    required_permission = "view_payroll"
    filterset_fields = ["year", "month", "status"]

    def get_queryset(self):
        return PayrollRun.objects.filter(tenant=self.request.tenant)

    @action(detail=False, methods=["post"])
    def process(self, request):
        now = timezone.now()
        month = int(request.data.get("month", now.month))
        year = int(request.data.get("year", now.year))
        try:
            run = PayrollService.process_payroll(
                tenant=request.tenant,
                month=month,
                year=year,
                performed_by=request.user,
                request=request,
            )
        except DjangoValidationError as exc:
            return Response({"success": False, "error": {"message": exc.messages[0]}}, status=400)
        return Response({"success": True, "data": PayrollRunSerializer(run).data}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        run = self.get_object()
        try:
            updated = PayrollService.approve_payroll(
                tenant=request.tenant, run=run, approver=request.user, request=request
            )
        except DjangoValidationError as exc:
            return Response({"success": False, "error": {"message": exc.messages[0]}}, status=400)
        return Response({"success": True, "data": PayrollRunSerializer(updated).data})

    @action(detail=True, methods=["post"], url_path="mark-paid")
    def mark_paid(self, request, pk=None):
        run = self.get_object()
        if run.status != PayrollRun.Status.APPROVED:
            return Response(
                {"success": False, "error": {"message": "Only Approved payroll runs can be marked Paid."}},
                status=400,
            )
        run.status = PayrollRun.Status.PAID
        run.save(update_fields=["status", "updated_at"])
        return Response({"success": True, "data": PayrollRunSerializer(run).data})

    @action(detail=True, methods=["get"])
    def payslips(self, request, pk=None):
        run = self.get_object()
        ps = run.payslips.select_related("employee", "payroll_run").all()
        return Response({"success": True, "results": PayslipSerializer(ps, many=True).data})

    @action(detail=True, methods=["get"], url_path="statutory-report")
    def statutory_report(self, request, pk=None):
        run = self.get_object()
        rtype = (request.query_params.get("type") or "PF").upper()
        report = PayrollService.build_statutory_report(run, rtype)
        return Response({"success": True, "data": report})


class ESSPayslipView(APIView):
    """Employee Self-Service endpoint for viewing published payslips & tax declarations."""

    permission_classes = [HasSubscriptionModule]
    required_module = "PAYROLL"

    def get(self, request):
        emp = Employee.objects.filter(tenant=request.tenant, user=request.user).first()
        if not emp:
            return Response({"success": True, "employee": None, "payslips": [], "declaration": None})
        payslips = Payslip.objects.filter(
            tenant=request.tenant, employee=emp, is_published=True
        ).select_related("payroll_run", "employee")
        decl = TaxDeclaration.objects.filter(tenant=request.tenant, employee=emp).order_by("-created_at").first()
        return Response(
            {
                "success": True,
                "employee": {"id": emp.id, "full_name": emp.full_name, "employee_code": emp.employee_code},
                "payslips": PayslipSerializer(payslips, many=True).data,
                "declaration": TaxDeclarationSerializer(decl).data if decl else None,
            }
        )

    def post(self, request):
        emp = Employee.objects.filter(tenant=request.tenant, user=request.user).first()
        if not emp:
            return Response({"success": False, "error": {"message": "No linked employee profile."}}, status=404)
        fy = request.data.get("financial_year", "2026-2027")
        decl, _ = TaxDeclaration.objects.update_or_create(
            tenant=request.tenant,
            employee=emp,
            financial_year=fy,
            defaults={
                "tax_regime": request.data.get("tax_regime", "New"),
                "section_80c": request.data.get("section_80c", 0),
                "section_80d": request.data.get("section_80d", 0),
                "hra_rent_annual": request.data.get("hra_rent_annual", 0),
                "nps_80ccd": request.data.get("nps_80ccd", 0),
                "other_exemptions": request.data.get("other_exemptions", 0),
            },
        )
        return Response({"success": True, "declaration": TaxDeclarationSerializer(decl).data})
