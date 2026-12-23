from decimal import Decimal, ROUND_HALF_UP
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditService
from apps.core.models import StatutoryConfiguration
from apps.core.serializers import StatutoryConfigurationSerializer
from apps.employees.models import Employee
from apps.notifications.services import NotificationService
from apps.payroll.models import (
    EmployeeCompensation,
    EmployeeLoan,
    PayrollRun,
    Payslip,
    RoleCompensationTemplate,
    TaxDeclaration,
)
from apps.payroll.serializers import (
    EmployeeCompensationSerializer,
    EmployeeLoanSerializer,
    PayrollRunSerializer,
    PayslipSerializer,
    RoleCompensationTemplateSerializer,
    TaxDeclarationSerializer,
)
from apps.payroll.services import PayrollService
from apps.permissions.services import user_has_permission
from common.exports import csv_download_response
from common.permissions import HasSubscriptionModule, HasTenantPermission, IsTenantUser


class RoleCompensationTemplateViewSet(viewsets.ModelViewSet):
    serializer_class = RoleCompensationTemplateSerializer
    permission_classes = [HasTenantPermission]
    required_module = "PAYROLL"
    permission_map = {
        "GET": ["view_payroll", "manage_recruitment"],
        "POST": ["process_payroll", "manage_recruitment"],
        "PUT": ["process_payroll", "manage_recruitment"],
        "PATCH": ["process_payroll", "manage_recruitment"],
        "DELETE": ["process_payroll", "manage_recruitment"],
    }
    filterset_fields = ["designation", "tax_regime", "work_state", "is_active"]

    def get_queryset(self):
        return RoleCompensationTemplate.objects.filter(tenant=self.request.tenant).select_related(
            "designation", "designation__department"
        )

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        designation = serializer.validated_data["designation"]
        if designation.tenant_id != request.tenant.id:
            return Response(
                {"success": False, "error": {"message": "Cross-tenant designation reference is prohibited."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        if RoleCompensationTemplate.objects.filter(tenant=request.tenant, designation=designation).exists():
            return Response(
                {
                    "success": False,
                    "error": {
                        "message": f"A compensation template for role '{designation.title}' already exists. Edit the existing template instead."
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        tpl = serializer.save(tenant=request.tenant)
        AuditService.log(
            action="ROLE_COMPENSATION_CREATED",
            module="Payroll",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=designation.code,
            success=True,
        )
        return Response({"success": True, "data": self.get_serializer(tpl).data}, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        designation = serializer.validated_data.get("designation", instance.designation)
        if designation.tenant_id != request.tenant.id:
            return Response(
                {"success": False, "error": {"message": "Cross-tenant designation reference is prohibited."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        tpl = serializer.save()
        AuditService.log(
            action="ROLE_COMPENSATION_UPDATED",
            module="Payroll",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=tpl.designation.code,
            success=True,
        )
        return Response({"success": True, "data": self.get_serializer(tpl).data})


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
        "export_csv": "view_payroll",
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

    @action(detail=True, methods=["get"], url_path="export-csv")
    def export_csv(self, request, pk=None):
        run = self.get_object()
        headers = [
            "Employee Code", "Employee Name", "Month", "Year", "Working Days", "Paid Days", "LOP Days",
            "Gross Earnings", "PF Employee", "ESI Employee", "Professional Tax", "TDS", "LWF Employee",
            "Loan Recovery", "Total Deductions", "Net Pay",
        ]
        rows = [
            [
                ps.employee.employee_code,
                ps.employee.full_name,
                run.month,
                run.year,
                ps.working_days,
                ps.paid_days,
                ps.lop_days,
                ps.gross_earnings,
                ps.pf_employee,
                ps.esi_employee,
                ps.professional_tax,
                ps.tds,
                ps.lwf_employee,
                ps.loan_recovery,
                ps.total_deductions,
                ps.net_pay,
            ]
            for ps in run.payslips.select_related("employee").all()
        ]
        return csv_download_response(f"salary_register_{run.year}_{run.month:02d}.csv", headers, rows)


class ESSPayslipView(APIView):
    """Employee Self-Service endpoint for viewing published payslips & tax declarations."""

    permission_classes = [HasSubscriptionModule]
    required_module = "PAYROLL"

    def get(self, request):
        emp = Employee.objects.filter(tenant=request.tenant, user=request.user).first()
        if not emp:
            return Response({"success": True, "employee": None, "payslips": [], "declaration": None, "salary_structure": None})
        payslips = Payslip.objects.filter(
            tenant=request.tenant, employee=emp, is_published=True
        ).select_related("payroll_run", "employee")
        decl = TaxDeclaration.objects.filter(tenant=request.tenant, employee=emp).order_by("-created_at").first()
        comp = (
            EmployeeCompensation.objects.filter(tenant=request.tenant, employee=emp, is_active=True)
            .order_by("-effective_from", "-created_at")
            .first()
        )
        return Response(
            {
                "success": True,
                "employee": {"id": emp.id, "full_name": emp.full_name, "employee_code": emp.employee_code},
                "payslips": PayslipSerializer(payslips, many=True).data,
                "declaration": TaxDeclarationSerializer(decl).data if decl else None,
                "salary_structure": EmployeeCompensationSerializer(comp).data if comp else None,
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


class EmployeeLoanViewSet(viewsets.ModelViewSet):
    serializer_class = EmployeeLoanSerializer
    permission_classes = [HasTenantPermission]
    required_module = "PAYROLL"
    action_permission_map = {
        "approve": "approve_payroll",
        "reject": "approve_payroll",
    }
    permission_map = {
        "GET": None,
        "POST": None,
        "PATCH": "process_payroll",
        "DELETE": "process_payroll",
    }
    filterset_fields = ["employee", "loan_type", "status"]

    def get_queryset(self):
        qs = (
            EmployeeLoan.objects.filter(tenant=self.request.tenant)
            .select_related("employee")
            .prefetch_related("repayments")
        )
        if not user_has_permission(self.request.user, self.request.tenant, "view_payroll"):
            return qs.filter(employee__user=self.request.user)
        return qs

    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        if not data.get("employee"):
            emp = Employee.objects.filter(tenant=request.tenant, user=request.user).first()
            if emp:
                data["employee"] = emp.id
        principal = Decimal(str(data.get("principal_amount", "0")))
        tenure = max(1, int(data.get("tenure_months", 6)))
        if not data.get("monthly_emi") and principal > Decimal("0"):
            data["monthly_emi"] = str((principal / Decimal(str(tenure))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
        if not data.get("start_deduction_date"):
            data["start_deduction_date"] = timezone.localdate().isoformat()

        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        emp = serializer.validated_data["employee"]
        if emp.tenant_id != request.tenant.id:
            return Response(
                {"success": False, "error": {"message": "Cross-tenant loan request is prohibited."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        if (
            emp.user_id != request.user.id
            and not user_has_permission(request.user, request.tenant, "view_payroll")
            and not user_has_permission(request.user, request.tenant, "process_payroll")
        ):
            return Response(
                {"success": False, "error": {"message": "You can only request loans/advances for yourself."}},
                status=status.HTTP_403_FORBIDDEN,
            )

        count = EmployeeLoan.objects.filter(tenant=request.tenant).count() + 1
        loan_num = f"LN-{timezone.localdate().strftime('%Y%m')}-{count:04d}"
        loan = serializer.save(
            tenant=request.tenant,
            loan_number=loan_num,
            outstanding_balance=serializer.validated_data["principal_amount"],
        )
        AuditService.log(
            action="LOAN_REQUESTED",
            module="Payroll",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=loan_num,
            success=True,
        )
        return Response({"success": True, "data": self.get_serializer(loan).data}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        loan = self.get_object()
        if loan.status != EmployeeLoan.Status.PENDING:
            return Response({"success": False, "error": {"message": "Only Pending loans can be approved."}}, status=400)
        loan.status = EmployeeLoan.Status.ACTIVE
        loan.approved_by = request.user
        loan.approved_at = timezone.now()
        loan.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])
        if loan.employee.user:
            NotificationService.create_in_app(
                user=loan.employee.user,
                tenant=request.tenant,
                title=f"Loan Approved ({loan.loan_number})",
                message=f"Your {loan.loan_type} of ₹{loan.principal_amount} is active (EMI ₹{loan.monthly_emi}/mo).",
                category="Account",
            )
        AuditService.log(
            action="LOAN_APPROVED",
            module="Payroll",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=loan.loan_number,
            success=True,
        )
        return Response({"success": True, "data": self.get_serializer(loan).data})

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        loan = self.get_object()
        if loan.status != EmployeeLoan.Status.PENDING:
            return Response({"success": False, "error": {"message": "Only Pending loans can be rejected."}}, status=400)
        loan.status = EmployeeLoan.Status.REJECTED
        loan.approved_by = request.user
        loan.approved_at = timezone.now()
        loan.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])
        AuditService.log(
            action="LOAN_REJECTED",
            module="Payroll",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=loan.loan_number,
            success=True,
        )
        return Response({"success": True, "data": self.get_serializer(loan).data})
