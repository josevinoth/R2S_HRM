from decimal import Decimal
from django.db import models

from apps.core.models import SalaryRecord, SalaryStructure, TenantScopedModel


class EmployeeCompensation(TenantScopedModel):
    employee = models.OneToOneField(
        "employees.Employee", on_delete=models.CASCADE, related_name="compensation"
    )
    salary_structure = models.ForeignKey(
        SalaryStructure, on_delete=models.SET_NULL, null=True, blank=True, related_name="compensations"
    )
    ctc_annual = models.DecimalField(max_digits=14, decimal_places=2)
    basic_monthly = models.DecimalField(max_digits=12, decimal_places=2)
    hra_monthly = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    special_allowance_monthly = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    other_allowances_monthly = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    tax_regime = models.CharField(
        max_length=10, choices=SalaryRecord.TaxRegime.choices, default=SalaryRecord.TaxRegime.NEW
    )
    work_state = models.CharField(max_length=100, default="Maharashtra")
    effective_from = models.DateField()
    pf_applicable = models.BooleanField(default=True)
    esi_applicable = models.BooleanField(default=True)
    pt_applicable = models.BooleanField(default=True)
    lwf_applicable = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "pay_employee_compensations"
        ordering = ["employee__employee_code"]

    @property
    def monthly_gross_fixed(self) -> Decimal:
        return (
            self.basic_monthly
            + self.hra_monthly
            + self.special_allowance_monthly
            + self.other_allowances_monthly
        )


class TaxDeclaration(TenantScopedModel):
    class Status(models.TextChoices):
        SUBMITTED = "Submitted", "Submitted"
        VERIFIED = "Verified", "Verified"
        LOCKED = "Locked", "Locked"

    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="tax_declarations"
    )
    financial_year = models.CharField(max_length=20, help_text="e.g. 2026-2027")
    tax_regime = models.CharField(
        max_length=10, choices=SalaryRecord.TaxRegime.choices, default=SalaryRecord.TaxRegime.NEW
    )
    section_80c = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    section_80d = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    hra_rent_annual = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    nps_80ccd = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    other_exemptions = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SUBMITTED)

    class Meta:
        db_table = "pay_tax_declarations"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "employee", "financial_year"],
                name="uq_pay_tax_decl_tenant_emp_fy",
            )
        ]


class PayrollRun(TenantScopedModel):
    class Status(models.TextChoices):
        DRAFT = "Draft", "Draft"
        PROCESSED = "Processed", "Processed"
        APPROVED = "Approved", "Approved"
        PAID = "Paid", "Paid"
        LOCKED = "Locked", "Locked"

    month = models.PositiveSmallIntegerField()
    year = models.PositiveSmallIntegerField()
    financial_year = models.CharField(max_length=20)
    pay_date = models.DateField()
    total_days = models.PositiveSmallIntegerField(default=30)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT, db_index=True)

    total_employees = models.PositiveIntegerField(default=0)
    total_gross = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0.00"))
    total_deductions = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0.00"))
    total_net_pay = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0.00"))
    total_employer_contributions = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0.00")
    )

    processed_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="processed_payrolls"
    )
    processed_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="approved_payrolls"
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    remarks = models.TextField(blank=True)

    class Meta:
        db_table = "pay_runs"
        ordering = ["-year", "-month"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "month", "year"], name="uq_pay_run_tenant_month_year"
            )
        ]


class Payslip(TenantScopedModel):
    payroll_run = models.ForeignKey(PayrollRun, on_delete=models.CASCADE, related_name="payslips")
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="payslips")

    working_days = models.DecimalField(max_digits=5, decimal_places=2)
    paid_days = models.DecimalField(max_digits=5, decimal_places=2)
    lop_days = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))

    gross_earnings = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    pf_employee = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    pf_employer = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    esi_employee = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    esi_employer = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    professional_tax = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    tds = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    lwf_employee = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    lwf_employer = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    gratuity_accrual = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    bonus_accrual = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    loan_recovery = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    total_deductions = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    net_pay = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    earnings_breakdown = models.JSONField(default=dict)
    deductions_breakdown = models.JSONField(default=dict)
    employer_breakdown = models.JSONField(default=dict)
    is_published = models.BooleanField(default=False)

    class Meta:
        db_table = "pay_payslips"
        ordering = ["employee__employee_code"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "payroll_run", "employee"],
                name="uq_pay_payslip_tenant_run_emp",
            )
        ]


class EmployeeLoan(TenantScopedModel):
    class LoanType(models.TextChoices):
        SALARY_ADVANCE = "Salary Advance", "Salary Advance"
        PERSONAL_LOAN = "Personal Loan", "Personal Loan"
        EMERGENCY_LOAN = "Emergency Loan", "Emergency Loan"
        FESTIVAL_ADVANCE = "Festival Advance", "Festival Advance"

    class Status(models.TextChoices):
        PENDING = "Pending", "Pending"
        ACTIVE = "Active", "Active"
        CLOSED = "Closed", "Closed"
        REJECTED = "Rejected", "Rejected"

    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="loans"
    )
    loan_number = models.CharField(max_length=40)
    loan_type = models.CharField(max_length=30, choices=LoanType.choices, default=LoanType.SALARY_ADVANCE)
    principal_amount = models.DecimalField(max_digits=12, decimal_places=2)
    monthly_emi = models.DecimalField(max_digits=12, decimal_places=2)
    tenure_months = models.PositiveIntegerField(default=6)
    outstanding_balance = models.DecimalField(max_digits=12, decimal_places=2)
    start_deduction_date = models.DateField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    reason = models.TextField(blank=True)
    approved_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="approved_loans"
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "pay_employee_loans"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "loan_number"], name="uq_pay_loan_tenant_num")
        ]


class LoanRepayment(TenantScopedModel):
    loan = models.ForeignKey(EmployeeLoan, on_delete=models.CASCADE, related_name="repayments")
    payroll_run = models.ForeignKey(
        PayrollRun, on_delete=models.SET_NULL, null=True, blank=True, related_name="loan_repayments"
    )
    month = models.PositiveSmallIntegerField()
    year = models.PositiveSmallIntegerField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_date = models.DateField()
    source = models.CharField(max_length=30, default="Payroll EMI")

    class Meta:
        db_table = "pay_loan_repayments"
        ordering = ["-payment_date", "-id"]


class RoleCompensationTemplate(TenantScopedModel):
    """
    Role-wise standard salary compensation template linked to a Designation.
    Pulled automatically during Offer Letter rollout and editable per candidate.
    """

    designation = models.OneToOneField(
        "employees.Designation",
        on_delete=models.CASCADE,
        related_name="compensation_template",
    )
    salary_structure = models.ForeignKey(
        SalaryStructure,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="role_templates",
    )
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
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "pay_role_compensations"
        ordering = ["designation__title"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "designation"], name="uq_pay_role_comp_tenant_desig"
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
