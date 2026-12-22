from django.conf import settings
from rest_framework import serializers
from apps.operations.models import (
    AppraisalCycle,
    CandidateApplication,
    CandidateOffer,
    CandidateStageHistory,
    EmployeeGoal,
    ExpenseClaim,
    JobPosting,
    PerformanceReview,
    SupportTicket,
    Workflow,
    WorkflowApproval,
    WorkflowStep,
)


class JobPostingSerializer(serializers.ModelSerializer):
    code = serializers.CharField(max_length=30, required=False, allow_blank=True)
    department_name = serializers.CharField(source="department.name", read_only=True, default=None)
    designation_title = serializers.CharField(source="designation.title", read_only=True, default=None)
    candidate_count = serializers.SerializerMethodField()

    class Meta:
        model = JobPosting
        fields = [
            "id", "title", "code", "department", "department_name",
            "designation", "designation_title", "employment_type",
            "openings_count", "location", "description", "status",
            "candidate_count", "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def get_candidate_count(self, obj):
        return obj.candidates.count()


class CandidateOfferSerializer(serializers.ModelSerializer):
    designation_title = serializers.CharField(source="offered_designation.title", read_only=True, default=None)
    department_name = serializers.CharField(source="department.name", read_only=True, default=None)
    released_by_email = serializers.CharField(source="released_by.email", read_only=True, default=None)
    monthly_gross_fixed = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    acceptance_url = serializers.SerializerMethodField()

    class Meta:
        model = CandidateOffer
        fields = [
            "id", "candidate", "offer_number", "offer_token", "acceptance_url",
            "role_template", "offered_designation", "designation_title",
            "department", "department_name", "offered_role_title",
            "work_location", "employment_type", "proposed_joining_date",
            "offer_valid_until", "probation_months", "notice_period_days",
            "ctc_annual", "basic_monthly", "hra_monthly", "conveyance_monthly",
            "special_allowance_monthly", "other_allowances_monthly",
            "monthly_gross_fixed", "variable_pay_annual", "joining_bonus",
            "tax_regime", "work_state", "pf_applicable", "esi_applicable",
            "pt_applicable", "lwf_applicable", "compensation_notes",
            "terms_and_conditions", "status", "released_by_email",
            "released_at", "responded_at", "accepted_signature_name",
            "candidate_remarks", "hr_processed", "created_at",
        ]
        read_only_fields = [
            "id", "candidate", "offer_number", "offer_token", "status",
            "released_at", "responded_at", "accepted_signature_name",
            "candidate_remarks", "hr_processed", "created_at",
        ]

    def get_acceptance_url(self, obj):
        return f"{settings.FRONTEND_URL}/offer-acceptance?token={obj.offer_token}"


class CandidateStageHistorySerializer(serializers.ModelSerializer):
    changed_by_name = serializers.SerializerMethodField()

    class Meta:
        model = CandidateStageHistory
        fields = [
            "id", "from_stage", "to_stage", "changed_at",
            "changed_by", "changed_by_name", "notes",
        ]

    def get_changed_by_name(self, obj):
        if obj.changed_by:
            return obj.changed_by.full_name or obj.changed_by.email
        return "Candidate / System"


class CandidateApplicationSerializer(serializers.ModelSerializer):
    job_code = serializers.CharField(source="job_posting.code", read_only=True)
    job_title = serializers.CharField(source="job_posting.title", read_only=True)
    job_department = serializers.IntegerField(source="job_posting.department_id", read_only=True, default=None)
    job_designation = serializers.IntegerField(source="job_posting.designation_id", read_only=True, default=None)
    job_location = serializers.CharField(source="job_posting.location", read_only=True, default="")
    job_employment_type = serializers.CharField(source="job_posting.employment_type", read_only=True, default="Full-Time")
    converted_employee_code = serializers.CharField(source="converted_employee.employee_code", read_only=True, default=None)
    latest_offer = serializers.SerializerMethodField()
    stage_history = CandidateStageHistorySerializer(many=True, read_only=True)

    class Meta:
        model = CandidateApplication
        fields = [
            "id", "job_posting", "job_code", "job_title", "job_department",
            "job_designation", "job_location", "job_employment_type",
            "full_name", "email", "phone", "gender",
            "experience_years", "current_ctc", "expected_ctc", "stage",
            "interview_date", "interview_panel", "interview_mode", "interview_feedback",
            "resume", "converted_employee", "converted_employee_code",
            "latest_offer", "stage_history", "rating", "notes", "created_at",
        ]
        read_only_fields = ["id", "converted_employee", "converted_employee_code", "created_at"]

    def get_latest_offer(self, obj):
        offer = obj.offers.exclude(status=CandidateOffer.Status.SUPERSEDED).order_by("-created_at").first()
        if not offer:
            offer = obj.offers.order_by("-created_at").first()
        if not offer:
            return None
        return CandidateOfferSerializer(offer).data


class AppraisalCycleSerializer(serializers.ModelSerializer):
    class Meta:
        model = AppraisalCycle
        fields = ["id", "name", "financial_year", "start_date", "end_date", "status", "created_at"]


class EmployeeGoalSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    cycle_name = serializers.CharField(source="cycle.name", read_only=True)

    class Meta:
        model = EmployeeGoal
        fields = [
            "id", "cycle", "cycle_name", "employee", "employee_name",
            "title", "description", "weightage", "target_date",
            "progress_percent", "status", "created_at",
        ]


class PerformanceReviewSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    cycle_name = serializers.CharField(source="cycle.name", read_only=True)

    class Meta:
        model = PerformanceReview
        fields = [
            "id", "cycle", "cycle_name", "employee", "employee_name",
            "reviewer", "self_rating", "manager_rating", "self_comments",
            "manager_comments", "status", "created_at",
        ]


class ExpenseClaimSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)

    class Meta:
        model = ExpenseClaim
        fields = [
            "id", "employee", "employee_code", "employee_name", "title",
            "category", "expense_date", "amount", "currency", "receipt",
            "description", "status", "reviewed_by", "reviewed_at",
            "review_remarks", "created_at",
        ]
        read_only_fields = ["id", "status", "reviewed_by", "reviewed_at", "review_remarks", "created_at"]


class SupportTicketSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="tenant.company_name", read_only=True)
    tenant_code = serializers.CharField(source="tenant.tenant_code", read_only=True)
    created_by_email = serializers.CharField(source="created_by.email", read_only=True, default=None)

    class Meta:
        model = SupportTicket
        fields = [
            "id", "ticket_number", "tenant", "tenant_code", "company_name",
            "created_by_email", "subject", "category", "priority",
            "description", "status", "resolution_notes", "assigned_to", "created_at",
        ]
        read_only_fields = ["id", "ticket_number", "tenant", "created_by_email", "created_at"]


class WorkflowStepSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkflowStep
        fields = ["id", "step_order", "approver_role_code", "approver_label"]


class WorkflowSerializer(serializers.ModelSerializer):
    steps = WorkflowStepSerializer(many=True, read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True, default="All Departments")

    class Meta:
        model = Workflow
        fields = [
            "id", "name", "module", "department", "department_name",
            "min_amount", "max_amount", "is_active", "steps", "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class WorkflowApprovalSerializer(serializers.ModelSerializer):
    workflow_name = serializers.CharField(source="workflow.name", read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True, default=None)
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True, default=None)

    class Meta:
        model = WorkflowApproval
        fields = [
            "id", "workflow", "workflow_name", "module", "record_reference",
            "employee", "employee_code", "employee_name", "amount",
            "current_step", "total_steps", "status", "step_history",
            "summary", "created_at",
        ]
        read_only_fields = ["id", "workflow", "current_step", "total_steps", "status", "step_history", "created_at"]
