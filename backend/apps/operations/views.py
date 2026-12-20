from decimal import Decimal
import uuid
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework import parsers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import TenantMembership
from apps.audit.services import AuditService
from apps.employees.models import Employee
from apps.employees.services import EmployeeService
from apps.notifications.services import NotificationService
from apps.operations.models import (
    AppraisalCycle,
    CandidateApplication,
    EmployeeGoal,
    ExpenseClaim,
    JobPosting,
    PerformanceReview,
    SupportTicket,
    Workflow,
    WorkflowApproval,
    WorkflowStep,
)
from apps.operations.serializers import (
    AppraisalCycleSerializer,
    CandidateApplicationSerializer,
    EmployeeGoalSerializer,
    ExpenseClaimSerializer,
    JobPostingSerializer,
    PerformanceReviewSerializer,
    SupportTicketSerializer,
    WorkflowApprovalSerializer,
    WorkflowSerializer,
)
from apps.payroll.models import PayrollRun
from apps.permissions.services import user_has_permission
from common.permissions import HasSubscriptionModule, HasTenantPermission, IsSuperAdmin, IsTenantUser
from common.referential_integrity import ProtectedDeleteMixin
from common.tenant_context import platform_unscoped_context


class JobPostingViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    serializer_class = JobPostingSerializer
    permission_classes = [HasTenantPermission]
    required_module = "RECRUITMENT"
    protected_relations = [("candidates", "candidate application(s)")]
    required_permission = "manage_recruitment"
    filterset_fields = ["status", "department"]
    search_fields = ["title", "code", "location"]

    def get_queryset(self):
        return JobPosting.objects.filter(tenant=self.request.tenant).select_related("department", "designation")

    @transaction.atomic
    def perform_create(self, serializer):
        raw_code = (serializer.validated_data.get("code") or "").strip().upper()
        if raw_code:
            job = serializer.save(tenant=self.request.tenant, posted_by=self.request.user, code=raw_code)
        else:
            job = serializer.save(
                tenant=self.request.tenant,
                posted_by=self.request.user,
                code=f"__TMP_{uuid.uuid4().hex[:12]}",
            )
            num = 10000 + job.id
            candidate_code = f"JO_{num}"
            while JobPosting.objects.filter(tenant=self.request.tenant, code=candidate_code).exclude(pk=job.pk).exists():
                num += 1
                candidate_code = f"JO_{num}"
            job.code = candidate_code
            job.save(update_fields=["code", "updated_at"])

        AuditService.log(
            action="JOB_POSTING_CREATED",
            module="Recruitment",
            user=self.request.user,
            tenant=self.request.tenant,
            request=self.request,
            record_reference=job.code,
            success=True,
        )


class CandidateApplicationViewSet(viewsets.ModelViewSet):
    serializer_class = CandidateApplicationSerializer
    permission_classes = [HasTenantPermission]
    required_module = "RECRUITMENT"
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]
    required_permission = "manage_recruitment"
    filterset_fields = ["job_posting", "stage"]
    search_fields = ["full_name", "email"]

    def get_queryset(self):
        return CandidateApplication.objects.filter(tenant=self.request.tenant).select_related(
            "job_posting", "converted_employee"
        )

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)

    @action(detail=True, methods=["post"], url_path="move-stage")
    def move_stage(self, request, pk=None):
        cand = self.get_object()
        new_stage = request.data.get("stage")
        if new_stage not in dict(CandidateApplication.Stage.choices):
            return Response({"success": False, "error": {"message": "Invalid candidate stage."}}, status=400)
        cand.stage = new_stage
        if "notes" in request.data:
            cand.notes = request.data["notes"]
        if "rating" in request.data:
            cand.rating = request.data["rating"]
        cand.save()
        AuditService.log(
            action="CANDIDATE_STAGE_UPDATED",
            module="Recruitment",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=str(cand.id),
            success=True,
            details={"stage": new_stage},
        )
        return Response({"success": True, "data": CandidateApplicationSerializer(cand).data})

    @action(detail=True, methods=["post"], url_path="schedule-interview")
    def schedule_interview(self, request, pk=None):
        cand = self.get_object()
        interview_date = request.data.get("interview_date")
        if not interview_date:
            return Response({"success": False, "error": {"message": "interview_date is required."}}, status=400)

        panel_names = []
        raw_ids = request.data.get("interview_panel_ids")
        if isinstance(raw_ids, list) and raw_ids:
            try:
                clean_ids = [int(x) for x in raw_ids]
            except (TypeError, ValueError):
                return Response(
                    {"success": False, "error": {"message": "Invalid employee ID in interview_panel_ids."}},
                    status=400,
                )
            emps = list(Employee.objects.filter(tenant=request.tenant, pk__in=clean_ids))
            if len(emps) != len(set(clean_ids)):
                return Response(
                    {"success": False, "error": {"message": "One or more selected panelists were not found in this company."}},
                    status=400,
                )
            emp_by_id = {e.id: e for e in emps}
            for eid in clean_ids:
                e = emp_by_id.get(eid)
                if e:
                    label = f"{e.full_name} ({e.employee_code})"
                    if label not in panel_names:
                        panel_names.append(label)

        free_panel = (request.data.get("interview_panel") or "").strip()
        if panel_names:
            cand.interview_panel = ", ".join(panel_names)
        elif free_panel:
            cand.interview_panel = free_panel
        else:
            cand.interview_panel = cand.interview_panel or ""

        cand.interview_date = interview_date
        cand.interview_mode = request.data.get("interview_mode", cand.interview_mode or "Video")
        if "interview_feedback" in request.data:
            cand.interview_feedback = request.data["interview_feedback"]
        if cand.stage in (CandidateApplication.Stage.APPLIED, CandidateApplication.Stage.SCREENING):
            cand.stage = CandidateApplication.Stage.INTERVIEW
        cand.save()
        AuditService.log(
            action="CANDIDATE_INTERVIEW_SCHEDULED",
            module="Recruitment",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=str(cand.id),
            success=True,
        )
        return Response({"success": True, "data": CandidateApplicationSerializer(cand).data})

    @action(detail=True, methods=["post"], url_path="convert-to-employee")
    def convert_to_employee(self, request, pk=None):
        cand = self.get_object()
        if cand.converted_employee_id:
            return Response(
                {"success": False, "error": {"message": "Candidate has already been converted to an employee."}},
                status=400,
            )
        if Employee.objects.filter(tenant=request.tenant, email__iexact=cand.email).exists():
            return Response(
                {"success": False, "error": {"message": f"An employee with email {cand.email} already exists."}},
                status=400,
            )

        name_parts = (cand.full_name or "").strip().split()
        first_name = name_parts[0] if name_parts else "New"
        last_name = " ".join(name_parts[1:]) if len(name_parts) > 1 else "Joiner"
        next_num = Employee.objects.filter(tenant=request.tenant).count() + 1
        emp_code = (request.data.get("employee_code") or f"EMP-{next_num:04d}").strip()
        doj = request.data.get("date_of_joining") or timezone.localdate().isoformat()

        try:
            with transaction.atomic():
                emp = EmployeeService.create_employee(
                    tenant=request.tenant,
                    validated_data={
                        "employee_code": emp_code,
                        "first_name": first_name,
                        "last_name": last_name,
                        "email": cand.email,
                        "phone": cand.phone,
                        "gender": cand.gender,
                        "department": cand.job_posting.department,
                        "designation": cand.job_posting.designation,
                        "employment_type": cand.job_posting.employment_type or Employee.EmploymentType.FULL_TIME,
                        "employment_status": Employee.EmploymentStatus.ONBOARDING,
                        "date_of_joining": doj,
                    },
                    performed_by=request.user,
                    request=request,
                )
                cand.converted_employee = emp
                cand.stage = CandidateApplication.Stage.HIRED
                cand.save(update_fields=["converted_employee", "stage", "updated_at"])
        except DjangoValidationError as exc:
            msg = exc.messages[0] if hasattr(exc, "messages") and exc.messages else str(exc)
            return Response({"success": False, "error": {"message": msg}}, status=400)

        AuditService.log(
            action="CANDIDATE_CONVERTED_TO_EMPLOYEE",
            module="Recruitment",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=f"{cand.id}->{emp.employee_code}",
            success=True,
        )
        return Response(
            {
                "success": True,
                "employee_id": emp.id,
                "employee_code": emp.employee_code,
                "data": CandidateApplicationSerializer(cand).data,
            },
            status=status.HTTP_201_CREATED,
        )


class AppraisalCycleViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    serializer_class = AppraisalCycleSerializer
    permission_classes = [HasTenantPermission]
    required_module = "PERFORMANCE"
    protected_relations = [
        ("goals", "employee goal(s)"),
        ("reviews", "performance review(s)"),
    ]
    permission_map = {
        "GET": None,
        "POST": "manage_performance",
        "PATCH": "manage_performance",
        "DELETE": "manage_performance",
    }

    def get_queryset(self):
        return AppraisalCycle.objects.filter(tenant=self.request.tenant)

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)


class EmployeeGoalViewSet(viewsets.ModelViewSet):
    serializer_class = EmployeeGoalSerializer
    permission_classes = [HasTenantPermission]
    required_module = "PERFORMANCE"
    permission_map = {
        "GET": None,
        "POST": None,
        "PATCH": None,
        "DELETE": "manage_performance",
    }
    filterset_fields = ["cycle", "employee", "status"]

    def get_queryset(self):
        return EmployeeGoal.objects.filter(tenant=self.request.tenant).select_related("employee", "cycle")

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)


class PerformanceReviewViewSet(viewsets.ModelViewSet):
    serializer_class = PerformanceReviewSerializer
    permission_classes = [HasTenantPermission]
    required_module = "PERFORMANCE"
    action_permission_map = {"submit_manager_review": "manage_performance"}
    permission_map = {
        "GET": None,
        "POST": "manage_performance",
        "PATCH": "manage_performance",
    }
    filterset_fields = ["cycle", "employee", "status"]

    def get_queryset(self):
        return PerformanceReview.objects.filter(tenant=self.request.tenant).select_related("employee", "cycle")

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)

    @action(detail=True, methods=["post"], url_path="manager-review")
    def submit_manager_review(self, request, pk=None):
        review = self.get_object()
        review.manager_rating = request.data.get("manager_rating")
        review.manager_comments = request.data.get("manager_comments", "")
        review.reviewer = request.user
        review.status = PerformanceReview.Status.COMPLETED
        review.save()
        return Response({"success": True, "data": PerformanceReviewSerializer(review).data})


class ExpenseClaimViewSet(viewsets.ModelViewSet):
    serializer_class = ExpenseClaimSerializer
    permission_classes = [HasTenantPermission]
    required_module = "EXPENSES"
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]
    action_permission_map = {"review": "approve_payroll"}
    permission_map = {
        "GET": None,
        "POST": None,
        "DELETE": "approve_payroll",
    }
    filterset_fields = ["status", "category", "employee"]

    def get_queryset(self):
        return ExpenseClaim.objects.filter(tenant=self.request.tenant).select_related("employee")

    def perform_create(self, serializer):
        claim = serializer.save(tenant=self.request.tenant)
        AuditService.log(
            action="EXPENSE_CLAIM_SUBMITTED",
            module="Expenses",
            user=self.request.user,
            tenant=self.request.tenant,
            request=self.request,
            record_reference=str(claim.id),
            success=True,
            details={"category": claim.category, "amount": str(claim.amount)},
        )

    @action(detail=True, methods=["post"])
    def review(self, request, pk=None):
        claim = self.get_object()
        decision = request.data.get("decision", "Approved")
        if decision not in (
            ExpenseClaim.Status.APPROVED,
            ExpenseClaim.Status.REJECTED,
            ExpenseClaim.Status.REIMBURSED,
        ):
            return Response({"success": False, "error": {"message": "Invalid expense decision."}}, status=400)
        claim.status = decision
        claim.reviewed_by = request.user
        claim.reviewed_at = timezone.now()
        claim.review_remarks = request.data.get("review_remarks", "")
        claim.save()
        AuditService.log(
            action=f"EXPENSE_{decision.upper()}",
            module="Expenses",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=str(claim.id),
            success=True,
        )
        return Response({"success": True, "data": ExpenseClaimSerializer(claim).data})


class WorkflowViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    serializer_class = WorkflowSerializer
    permission_classes = [HasTenantPermission]
    required_module = "CORE_HR"
    protected_relations = [("approvals", "workflow approval request(s)")]
    action_permission_map = {"run_daily_alerts": "manage_company_settings"}
    permission_map = {
        "GET": None,
        "POST": "manage_company_settings",
        "PATCH": "manage_company_settings",
        "DELETE": "manage_company_settings",
    }
    filterset_fields = ["module", "is_active"]

    def get_queryset(self):
        return (
            Workflow.objects.filter(tenant=self.request.tenant)
            .select_related("department")
            .prefetch_related("steps")
        )

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        steps_data = request.data.get("steps") or []
        if not steps_data:
            return Response(
                {"success": False, "error": {"message": "Provide at least one workflow approval step."}},
                status=400,
            )
        wf = serializer.save(tenant=request.tenant)
        for idx, st in enumerate(steps_data, start=1):
            WorkflowStep.objects.create(
                tenant=request.tenant,
                workflow=wf,
                step_order=int(st.get("step_order", idx)),
                approver_role_code=st["approver_role_code"],
                approver_label=st.get("approver_label") or st["approver_role_code"],
            )
        wf = self.get_queryset().get(pk=wf.pk)
        AuditService.log(
            action="WORKFLOW_CREATED",
            module="Workflow",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=wf.name,
            success=True,
        )
        return Response({"success": True, "data": self.get_serializer(wf).data}, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], url_path="run-daily-alerts")
    def run_daily_alerts(self, request):
        from apps.enterprise.tasks import run_hr_daily_reminders_task

        res = run_hr_daily_reminders_task(tenant_id=request.tenant.id)
        return Response({"success": True, **res})


class WorkflowApprovalViewSet(viewsets.ModelViewSet):
    serializer_class = WorkflowApprovalSerializer
    permission_classes = [HasTenantPermission]
    required_module = "CORE_HR"
    action_permission_map = {"decide": None}
    permission_map = {
        "GET": None,
        "POST": None,
    }
    filterset_fields = ["module", "status", "employee"]

    def get_queryset(self):
        return WorkflowApproval.objects.filter(tenant=self.request.tenant).select_related("workflow", "employee")

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        if not data.get("employee"):
            emp = Employee.objects.filter(tenant=request.tenant, user=request.user).first()
            if emp:
                data["employee"] = emp.id

        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        emp = d.get("employee")
        if emp and emp.tenant_id != request.tenant.id:
            return Response({"success": False, "error": {"message": "Cross-tenant workflow request prohibited."}}, status=403)

        amount = d.get("amount") or Decimal("0.00")
        wf_qs = Workflow.objects.filter(
            tenant=request.tenant, module=d["module"], is_active=True, min_amount__lte=amount
        ).filter(Q(max_amount__isnull=True) | Q(max_amount__gte=amount))
        if emp and emp.department_id:
            wf = wf_qs.filter(Q(department_id=emp.department_id) | Q(department__isnull=True)).order_by("-department_id").first()
        else:
            wf = wf_qs.filter(department__isnull=True).first() or wf_qs.first()
        if not wf:
            return Response(
                {"success": False, "error": {"message": f"No active workflow configured for module '{d['module']}'."}},
                status=400,
            )

        steps = list(wf.steps.order_by("step_order"))
        total_steps = max(1, len(steps))
        approval = serializer.save(
            tenant=request.tenant,
            workflow=wf,
            requested_by=request.user,
            current_step=1,
            total_steps=total_steps,
            step_history=[],
        )
        if steps:
            step1_role = steps[0].approver_role_code
            for m in TenantMembership.objects.select_related("user").filter(
                tenant=request.tenant,
                is_active=True,
                user__user_roles__tenant=request.tenant,
                user__user_roles__role__code=step1_role,
            ).distinct():
                NotificationService.create_in_app(
                    user=m.user,
                    tenant=request.tenant,
                    title=f"Approval Needed (Step 1/{total_steps}): {wf.module}",
                    message=f"{approval.record_reference} awaiting review by {steps[0].approver_label}.",
                    category="Workflow",
                )
        return Response({"success": True, "data": self.get_serializer(approval).data}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def decide(self, request, pk=None):
        approval = self.get_object()
        if approval.status != WorkflowApproval.Status.PENDING:
            return Response({"success": False, "error": {"message": "Approval request already finalized."}}, status=400)

        steps = list(approval.workflow.steps.order_by("step_order"))
        step_obj = next((s for s in steps if s.step_order == approval.current_step), None)
        user_roles = set(
            request.user.user_roles.filter(tenant=request.tenant).values_list("role__code", flat=True)
        )
        is_admin = user_has_permission(request.user, request.tenant, "manage_company_settings")
        if step_obj and not is_admin and step_obj.approver_role_code not in user_roles:
            return Response(
                {
                    "success": False,
                    "error": {"message": f"Step {approval.current_step} requires role {step_obj.approver_role_code}."},
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        approve = bool(request.data.get("approve", True))
        remarks = request.data.get("remarks", "")
        history = list(approval.step_history or [])
        history.append(
            {
                "step": approval.current_step,
                "role": step_obj.approver_role_code if step_obj else "ADMIN",
                "actor": request.user.email,
                "decision": "Approved" if approve else "Rejected",
                "remarks": remarks,
                "timestamp": timezone.now().isoformat(),
            }
        )
        approval.step_history = history

        if not approve:
            approval.status = WorkflowApproval.Status.REJECTED
        elif approval.current_step >= approval.total_steps:
            approval.status = WorkflowApproval.Status.APPROVED
        else:
            approval.current_step += 1

        approval.save()
        if approval.status in (WorkflowApproval.Status.APPROVED, WorkflowApproval.Status.REJECTED) and approval.employee and approval.employee.user:
            NotificationService.create_in_app(
                user=approval.employee.user,
                tenant=request.tenant,
                title=f"Workflow {approval.status}: {approval.module}",
                message=f"Request {approval.record_reference} has been {approval.status.lower()}.",
                category="Workflow",
            )
        AuditService.log(
            action="WORKFLOW_STEP_DECIDED",
            module="Workflow",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=f"{approval.record_reference}:S{history[-1]['step']}",
            success=True,
            details={"decision": history[-1]["decision"], "status": approval.status},
        )
        return Response({"success": True, "data": self.get_serializer(approval).data})


class HRAnalyticsReportView(APIView):
    permission_classes = [HasSubscriptionModule]
    required_module = "REPORTS"

    def get(self, request):
        tenant = request.tenant
        dept_counts = list(
            Employee.objects.filter(tenant=tenant)
            .values("department__name")
            .annotate(count=Count("id"))
            .order_by("-count")
        )
        headcount_by_dept = [
            {"department": row["department__name"] or "Unassigned", "count": row["count"]}
            for row in dept_counts
        ]

        payroll_trend = [
            {
                "period": f"{r.month:02d}/{r.year}",
                "gross": float(r.total_gross),
                "net": float(r.total_net_pay),
            }
            for r in PayrollRun.objects.filter(tenant=tenant).order_by("year", "month")[:12]
        ]

        expense_by_cat = [
            {"category": row["category"], "amount": float(row["total"] or 0)}
            for row in ExpenseClaim.objects.filter(tenant=tenant)
            .values("category")
            .annotate(total=Sum("amount"))
        ]

        pipeline = [
            {"stage": row["stage"], "count": row["count"]}
            for row in CandidateApplication.objects.filter(tenant=tenant)
            .values("stage")
            .annotate(count=Count("id"))
        ]

        return Response(
            {
                "success": True,
                "data": {
                    "headcount_by_department": headcount_by_dept,
                    "payroll_trend": payroll_trend,
                    "expense_by_category": expense_by_cat,
                    "recruitment_pipeline": pipeline,
                },
            }
        )


class CompanySupportTicketViewSet(viewsets.ModelViewSet):
    serializer_class = SupportTicketSerializer
    permission_classes = [IsTenantUser]
    filterset_fields = ["status", "priority", "category"]

    def get_queryset(self):
        return SupportTicket.objects.filter(tenant=self.request.tenant).select_related("tenant", "created_by")

    def perform_create(self, serializer):
        t_num = f"R2S-TKT-{uuid.uuid4().hex[:8].upper()}"
        ticket = serializer.save(
            tenant=self.request.tenant,
            created_by=self.request.user,
            ticket_number=t_num,
        )
        AuditService.log(
            action="SUPPORT_TICKET_CREATED",
            module="Support",
            user=self.request.user,
            tenant=self.request.tenant,
            request=self.request,
            record_reference=ticket.ticket_number,
            success=True,
        )


class SaasSupportTicketViewSet(viewsets.ModelViewSet):
    serializer_class = SupportTicketSerializer
    permission_classes = [IsSuperAdmin]
    filterset_fields = ["status", "priority", "category", "tenant"]
    search_fields = ["ticket_number", "subject", "tenant__company_name"]

    def get_queryset(self):
        return SupportTicket.unscoped_objects.select_related("tenant", "created_by").all()

    def list(self, request, *args, **kwargs):
        with platform_unscoped_context():
            return super().list(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        with platform_unscoped_context():
            return super().retrieve(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        with platform_unscoped_context():
            return super().partial_update(request, *args, **kwargs)

    @action(detail=True, methods=["post"])
    def resolve(self, request, pk=None):
        with platform_unscoped_context():
            ticket = SupportTicket.unscoped_objects.get(pk=pk)
            ticket.status = request.data.get("status", SupportTicket.Status.RESOLVED)
            ticket.resolution_notes = request.data.get("resolution_notes", "")
            ticket.assigned_to = request.user
            ticket.save()
        AuditService.log(
            action="SUPPORT_TICKET_RESOLVED",
            module="Support",
            user=request.user,
            tenant=ticket.tenant,
            request=request,
            record_reference=ticket.ticket_number,
            success=True,
        )
        return Response({"success": True, "data": SupportTicketSerializer(ticket).data})
