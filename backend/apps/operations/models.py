from decimal import Decimal
import uuid
from django.db import models
from django.utils import timezone

from apps.core.models import SalaryRecord, TenantScopedModel


class JobPosting(TenantScopedModel):
    class Status(models.TextChoices):
        DRAFT = "Draft", "Draft"
        OPEN = "Open", "Open"
        ON_HOLD = "On Hold", "On Hold"
        CLOSED = "Closed", "Closed"

    title = models.CharField(max_length=150)
    code = models.CharField(max_length=30)
    department = models.ForeignKey(
        "employees.Department", on_delete=models.SET_NULL, null=True, blank=True, related_name="job_postings"
    )
    designation = models.ForeignKey(
        "employees.Designation", on_delete=models.SET_NULL, null=True, blank=True, related_name="job_postings"
    )
    employment_type = models.CharField(max_length=30, default="Full-Time")
    openings_count = models.PositiveIntegerField(default=1)
    location = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN, db_index=True)
    posted_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="job_postings"
    )

    class Meta:
        db_table = "ops_job_postings"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "code"], name="uq_ops_job_tenant_code")
        ]


class CandidateApplication(TenantScopedModel):
    class Stage(models.TextChoices):
        APPLIED = "Applied", "Applied"
        SCREENING = "Screening", "Screening"
        INTERVIEW = "Interview", "Interview"
        OFFERED = "Offered", "Offered"
        OFFER_ACCEPTED = "Offer Accepted", "Offer Accepted"
        OFFER_REJECTED = "Offer Rejected", "Offer Rejected"
        OFFER_ON_HOLD = "Offer On Hold", "Offer On Hold"
        OFFER_WITHDRAWN = "Offer Withdrawn", "Offer Withdrawn"
        OFFER_DECLINED = "Offer Declined", "Offer Declined"
        HIRED = "Hired", "Hired"
        JOINED = "Joined", "Joined"
        NO_SHOW = "No Show", "No Show"
        REJECTED = "Rejected", "Rejected"

    class Gender(models.TextChoices):
        MALE = "Male", "Male"
        FEMALE = "Female", "Female"
        OTHER = "Other", "Other"
        PREFER_NOT_TO_SAY = "Prefer not to say", "Prefer not to say"

    job_posting = models.ForeignKey(JobPosting, on_delete=models.CASCADE, related_name="candidates")
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    gender = models.CharField(max_length=30, choices=Gender.choices, blank=True, default="")
    experience_years = models.DecimalField(max_digits=4, decimal_places=1, default=Decimal("0.0"))
    current_ctc = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    expected_ctc = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    stage = models.CharField(max_length=20, choices=Stage.choices, default=Stage.APPLIED, db_index=True)
    interview_date = models.DateTimeField(null=True, blank=True)
    interview_panel = models.CharField(max_length=200, blank=True)
    interview_mode = models.CharField(max_length=30, default="Video")
    interview_feedback = models.TextField(blank=True)
    resume = models.FileField(upload_to="resumes/%Y/%m/", null=True, blank=True)
    converted_employee = models.ForeignKey(
        "employees.Employee",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recruitment_candidate",
    )
    rating = models.PositiveSmallIntegerField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "ops_candidates"
        ordering = ["-created_at"]


class CandidateOffer(TenantScopedModel):
    """
    Formal employment offer released to a candidate with role-linked and
    candidate-customizable compensation breakup plus tokenized acceptance workflow.
    """

    class Status(models.TextChoices):
        RELEASED = "Released", "Released"
        ACCEPTED = "Accepted", "Accepted"
        DECLINED = "Declined", "Declined"
        SUPERSEDED = "Superseded", "Superseded"
        WITHDRAWN = "Withdrawn", "Withdrawn"

    candidate = models.ForeignKey(
        CandidateApplication, on_delete=models.CASCADE, related_name="offers"
    )
    offer_number = models.CharField(max_length=40)
    offer_token = models.UUIDField(default=uuid.uuid4, unique=True, db_index=True)

    role_template = models.ForeignKey(
        "payroll.RoleCompensationTemplate",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="offers",
    )
    offered_designation = models.ForeignKey(
        "employees.Designation",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="candidate_offers",
    )
    department = models.ForeignKey(
        "employees.Department",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="candidate_offers",
    )
    offered_role_title = models.CharField(max_length=150)
    work_location = models.CharField(max_length=120, blank=True)
    employment_type = models.CharField(max_length=30, default="Full-Time")
    proposed_joining_date = models.DateField()
    offer_valid_until = models.DateField()
    probation_months = models.PositiveSmallIntegerField(default=6)
    notice_period_days = models.PositiveSmallIntegerField(default=30)

    # Editable Compensation Breakdown (can override Role Template per candidate)
    ctc_annual = models.DecimalField(max_digits=14, decimal_places=2)
    basic_monthly = models.DecimalField(max_digits=12, decimal_places=2)
    hra_monthly = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    conveyance_monthly = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    special_allowance_monthly = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    other_allowances_monthly = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    variable_pay_annual = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    joining_bonus = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    tax_regime = models.CharField(
        max_length=10, choices=SalaryRecord.TaxRegime.choices, default=SalaryRecord.TaxRegime.NEW
    )
    work_state = models.CharField(max_length=100, default="Maharashtra")
    pf_applicable = models.BooleanField(default=True)
    esi_applicable = models.BooleanField(default=False)
    pt_applicable = models.BooleanField(default=True)
    lwf_applicable = models.BooleanField(default=True)
    compensation_notes = models.TextField(blank=True)
    terms_and_conditions = models.TextField(blank=True)

    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.RELEASED, db_index=True
    )
    released_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="released_offers",
    )
    released_at = models.DateTimeField(null=True, blank=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    accepted_signature_name = models.CharField(max_length=150, blank=True)
    candidate_remarks = models.TextField(blank=True)
    candidate_ip = models.CharField(max_length=64, blank=True)
    hr_processed = models.BooleanField(default=False)

    class Meta:
        db_table = "ops_candidate_offers"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "offer_number"], name="uq_ops_offer_tenant_num"
            )
        ]

    @property
    def monthly_gross_fixed(self) -> Decimal:
        return (
            self.basic_monthly
            + self.hra_monthly
            + self.conveyance_monthly
            + self.special_allowance_monthly
            + self.other_allowances_monthly
        )


class CandidateStageHistory(TenantScopedModel):
    """
    Chronological audit trail of every recruitment stage transition and milestone
    timestamp (Application, Screening, Interview, Offer Released/Accepted, Hired, etc.).
    """

    candidate = models.ForeignKey(
        CandidateApplication, on_delete=models.CASCADE, related_name="stage_history"
    )
    from_stage = models.CharField(max_length=30, blank=True, default="")
    to_stage = models.CharField(max_length=30, choices=CandidateApplication.Stage.choices)
    changed_at = models.DateTimeField(default=timezone.now, db_index=True)
    changed_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="candidate_stage_changes",
    )
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "ops_candidate_stage_history"
        ordering = ["changed_at", "id"]


class AppraisalCycle(TenantScopedModel):
    class Status(models.TextChoices):
        DRAFT = "Draft", "Draft"
        ACTIVE = "Active", "Active"
        COMPLETED = "Completed", "Completed"

    name = models.CharField(max_length=150)
    financial_year = models.CharField(max_length=20)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)

    class Meta:
        db_table = "ops_appraisal_cycles"
        ordering = ["-start_date"]


class EmployeeGoal(TenantScopedModel):
    class Status(models.TextChoices):
        NOT_STARTED = "Not Started", "Not Started"
        IN_PROGRESS = "In Progress", "In Progress"
        COMPLETED = "Completed", "Completed"

    cycle = models.ForeignKey(AppraisalCycle, on_delete=models.CASCADE, related_name="goals")
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="goals")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    weightage = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("25.00"))
    target_date = models.DateField(null=True, blank=True)
    progress_percent = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.IN_PROGRESS)

    class Meta:
        db_table = "ops_employee_goals"
        ordering = ["-created_at"]


class PerformanceReview(TenantScopedModel):
    class Status(models.TextChoices):
        SELF_REVIEW = "Self Review", "Self Review"
        MANAGER_REVIEW = "Manager Review", "Manager Review"
        COMPLETED = "Completed", "Completed"

    cycle = models.ForeignKey(AppraisalCycle, on_delete=models.CASCADE, related_name="reviews")
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="reviews")
    reviewer = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="conducted_reviews"
    )
    self_rating = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True)
    manager_rating = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True)
    self_comments = models.TextField(blank=True)
    manager_comments = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SELF_REVIEW)

    class Meta:
        db_table = "ops_performance_reviews"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "cycle", "employee"], name="uq_ops_review_tenant_cycle_emp"
            )
        ]


class ExpenseClaim(TenantScopedModel):
    class Category(models.TextChoices):
        TRAVEL = "Travel", "Travel"
        MEALS = "Meals", "Meals & Food"
        ACCOMMODATION = "Accommodation", "Accommodation"
        INTERNET = "Internet", "Internet & Phone"
        EQUIPMENT = "Equipment", "Office Equipment"
        OTHER = "Other", "Other"

    class Status(models.TextChoices):
        PENDING = "Pending", "Pending"
        APPROVED = "Approved", "Approved"
        REJECTED = "Rejected", "Rejected"
        REIMBURSED = "Reimbursed", "Reimbursed"

    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="expense_claims")
    title = models.CharField(max_length=200)
    category = models.CharField(max_length=30, choices=Category.choices, default=Category.TRAVEL)
    expense_date = models.DateField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=10, default="INR")
    receipt = models.FileField(upload_to="tenant_expenses/%Y/%m/", null=True, blank=True)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    reviewed_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_expenses"
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_remarks = models.TextField(blank=True)

    class Meta:
        db_table = "ops_expense_claims"
        ordering = ["-created_at"]


class SupportTicket(TenantScopedModel):
    class Category(models.TextChoices):
        TECHNICAL = "Technical", "Technical"
        BILLING = "Billing", "Billing & Subscription"
        PAYROLL = "Payroll", "Payroll & Statutory"
        ACCESS = "Access", "Access & RBAC"
        GENERAL = "General", "General"

    class Priority(models.TextChoices):
        LOW = "Low", "Low"
        MEDIUM = "Medium", "Medium"
        HIGH = "High", "High"
        CRITICAL = "Critical", "Critical"

    class Status(models.TextChoices):
        OPEN = "Open", "Open"
        IN_PROGRESS = "In Progress", "In Progress"
        RESOLVED = "Resolved", "Resolved"
        CLOSED = "Closed", "Closed"

    ticket_number = models.CharField(max_length=40, unique=True)
    created_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="created_tickets"
    )
    subject = models.CharField(max_length=200)
    category = models.CharField(max_length=30, choices=Category.choices, default=Category.GENERAL)
    priority = models.CharField(max_length=20, choices=Priority.choices, default=Priority.MEDIUM)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN, db_index=True)
    resolution_notes = models.TextField(blank=True)
    assigned_to = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_tickets"
    )

    class Meta:
        db_table = "ops_support_tickets"
        ordering = ["-created_at"]


class Workflow(TenantScopedModel):
    MODULE_CHOICES = [
        ("Leave", "Leave"),
        ("Attendance", "Attendance Regularization"),
        ("Expense", "Expense Claim"),
        ("Loan", "Employee Loan / Advance"),
        ("Onboarding", "Employee Onboarding"),
        ("Offboarding", "Employee Offboarding"),
        ("Salary Revision", "Salary Revision"),
    ]

    name = models.CharField(max_length=150)
    module = models.CharField(max_length=40, choices=MODULE_CHOICES, db_index=True)
    department = models.ForeignKey(
        "employees.Department", on_delete=models.SET_NULL, null=True, blank=True, related_name="workflows"
    )
    min_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    max_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "ops_workflows"
        ordering = ["module", "name"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "name"], name="uq_ops_workflow_tenant_name")
        ]


class WorkflowStep(TenantScopedModel):
    workflow = models.ForeignKey(Workflow, on_delete=models.CASCADE, related_name="steps")
    step_order = models.PositiveSmallIntegerField()
    approver_role_code = models.CharField(max_length=50)
    approver_label = models.CharField(max_length=120, blank=True)

    class Meta:
        db_table = "ops_workflow_steps"
        ordering = ["step_order"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "workflow", "step_order"],
                name="uq_ops_wf_step_order",
            )
        ]


class WorkflowApproval(TenantScopedModel):
    class Status(models.TextChoices):
        PENDING = "Pending", "Pending"
        APPROVED = "Approved", "Approved"
        REJECTED = "Rejected", "Rejected"

    workflow = models.ForeignKey(Workflow, on_delete=models.CASCADE, related_name="approvals")
    module = models.CharField(max_length=40, db_index=True)
    record_reference = models.CharField(max_length=80)
    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.SET_NULL, null=True, blank=True, related_name="workflow_approvals"
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    current_step = models.PositiveSmallIntegerField(default=1)
    total_steps = models.PositiveSmallIntegerField(default=1)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    step_history = models.JSONField(default=list)
    requested_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="workflow_requests"
    )
    summary = models.TextField(blank=True)

    class Meta:
        db_table = "ops_workflow_approvals"
        ordering = ["-created_at"]
