from rest_framework import serializers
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


class CandidateApplicationSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source="job_posting.title", read_only=True)
    converted_employee_code = serializers.CharField(source="converted_employee.employee_code", read_only=True, default=None)

    class Meta:
        model = CandidateApplication
        fields = [
            "id", "job_posting", "job_title", "full_name", "email", "phone", "gender",
            "experience_years", "current_ctc", "expected_ctc", "stage",
            "interview_date", "interview_panel", "interview_mode", "interview_feedback",
            "resume", "converted_employee", "converted_employee_code",
            "rating", "notes", "created_at",
        ]
        read_only_fields = ["id", "converted_employee", "converted_employee_code", "created_at"]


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
