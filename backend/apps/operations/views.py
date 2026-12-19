from decimal import Decimal
import uuid
from django.db.models import Count, Sum
from django.utils import timezone
from rest_framework import parsers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditService
from apps.employees.models import Employee
from apps.operations.models import (
    AppraisalCycle,
    CandidateApplication,
    EmployeeGoal,
    ExpenseClaim,
    JobPosting,
    PerformanceReview,
    SupportTicket,
)
from apps.operations.serializers import (
    AppraisalCycleSerializer,
    CandidateApplicationSerializer,
    EmployeeGoalSerializer,
    ExpenseClaimSerializer,
    JobPostingSerializer,
    PerformanceReviewSerializer,
    SupportTicketSerializer,
)
from apps.payroll.models import PayrollRun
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

    def perform_create(self, serializer):
        job = serializer.save(tenant=self.request.tenant, posted_by=self.request.user)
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
    required_permission = "manage_recruitment"
    filterset_fields = ["job_posting", "stage"]
    search_fields = ["full_name", "email"]

    def get_queryset(self):
        return CandidateApplication.objects.filter(tenant=self.request.tenant).select_related("job_posting")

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
