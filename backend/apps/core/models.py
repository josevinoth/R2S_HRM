from decimal import Decimal
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import models

from apps.core.managers import TenantAwareManager
from common.tenant_context import get_current_tenant_id, is_tenant_scope_bypassed


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class TenantScopedModel(TimeStampedModel):
    """
    Base model for every tenant-owned business entity.
    Enforces tenant binding on save and uses TenantAwareManager by default.
    """

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        db_index=True,
        related_name="%(app_label)s_%(class)s_set",
    )

    objects = TenantAwareManager()
    unscoped_objects = models.Manager()

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        current_tid = get_current_tenant_id()
        if not is_tenant_scope_bypassed() and current_tid is not None:
            if self.tenant_id is None:
                self.tenant_id = current_tid
            elif self.tenant_id != current_tid:
                raise PermissionDenied("Cross-tenant write operation is prohibited.")
        if self.tenant_id is None:
            raise ValidationError("tenant is required for tenant-scoped records.")
        super().save(*args, **kwargs)


class EmployeeRecord(TenantScopedModel):
    """
    Phase 1 Employee foundation record used for tenant employee counting,
    billable employee policies, and cross-tenant isolation verification.
    """

    class EmploymentStatus(models.TextChoices):
        ACTIVE = "Active", "Active"
        NOTICE_PERIOD = "Notice Period", "Notice Period"
        INACTIVE = "Inactive", "Inactive"
        TERMINATED = "Terminated", "Terminated"
        DRAFT = "Draft", "Draft"

    employee_code = models.CharField(max_length=50)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField()
    department = models.CharField(max_length=100, blank=True)
    designation = models.CharField(max_length=100, blank=True)
    employment_status = models.CharField(
        max_length=20,
        choices=EmploymentStatus.choices,
        default=EmploymentStatus.ACTIVE,
    )
    date_of_joining = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "hr_employee_records"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "employee_code"], name="uq_employee_tenant_code"),
            models.UniqueConstraint(fields=["tenant", "email"], name="uq_employee_tenant_email"),
        ]
        indexes = [
            models.Index(fields=["tenant", "employment_status"]),
        ]

    def __str__(self):
        return f"{self.employee_code} - {self.first_name} {self.last_name}"


class SalaryRecord(TenantScopedModel):
    """
    Phase 1 Salary foundation record (sensitive data; Phase 4 handles full payroll runs).
    """

    class TaxRegime(models.TextChoices):
        OLD = "Old", "Old Regime"
        NEW = "New", "New Regime"

    employee = models.ForeignKey(EmployeeRecord, on_delete=models.CASCADE, related_name="salary_records")
    ctc_annual = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    basic_monthly = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    tax_regime = models.CharField(max_length=10, choices=TaxRegime.choices, default=TaxRegime.NEW)
    effective_from = models.DateField()

    class Meta:
        db_table = "hr_salary_records"
        indexes = [models.Index(fields=["tenant", "employee"])]

    def clean(self):
        if self.employee_id and self.tenant_id and self.employee.tenant_id != self.tenant_id:
            raise ValidationError("Employee must belong to the same tenant.")


class AttendanceRecord(TenantScopedModel):
    """Phase 1 Attendance foundation record for cross-tenant isolation verification."""

    class Status(models.TextChoices):
        PRESENT = "Present", "Present"
        ABSENT = "Absent", "Absent"
        HALF_DAY = "Half Day", "Half Day"
        ON_LEAVE = "On Leave", "On Leave"

    employee = models.ForeignKey(EmployeeRecord, on_delete=models.CASCADE, related_name="attendance_records")
    attendance_date = models.DateField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PRESENT)
    check_in = models.TimeField(null=True, blank=True)
    check_out = models.TimeField(null=True, blank=True)

    class Meta:
        db_table = "hr_attendance_records"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "employee", "attendance_date"],
                name="uq_attendance_tenant_emp_date",
            )
        ]


class DocumentRecord(TenantScopedModel):
    """Phase 1 Document foundation record for cross-tenant isolation verification."""

    employee = models.ForeignKey(
        EmployeeRecord, on_delete=models.CASCADE, null=True, blank=True, related_name="documents"
    )
    title = models.CharField(max_length=255)
    category = models.CharField(max_length=100, default="General")
    file_key = models.CharField(max_length=512)
    uploaded_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="uploaded_documents"
    )

    class Meta:
        db_table = "hr_document_records"
        indexes = [models.Index(fields=["tenant", "category"])]


class StatutoryConfiguration(TenantScopedModel):
    """
    Phase 1 Indian Payroll Foundation (Phase 4 will execute calculations).
    Supports state-specific and effective-date-based statutory rules without
    hardcoding tax slabs or statutory rates in code.
    """

    class StatutoryType(models.TextChoices):
        PF = "PF", "Provident Fund"
        ESI = "ESI", "Employee State Insurance"
        PT = "PT", "Professional Tax"
        TDS = "TDS", "Income Tax / TDS"
        LWF = "LWF", "Labour Welfare Fund"
        GRATUITY = "GRATUITY", "Gratuity"
        BONUS = "BONUS", "Bonus"

    statutory_type = models.CharField(max_length=20, choices=StatutoryType.choices)
    state = models.CharField(max_length=100, blank=True, help_text="State for PT/LWF or ALL for central")
    financial_year = models.CharField(max_length=20, help_text="e.g. 2026-2027")
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    config_data = models.JSONField(default=dict, help_text="Rates, slabs, thresholds, and employer/employee shares")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "payroll_statutory_configurations"
        indexes = [
            models.Index(fields=["tenant", "statutory_type", "effective_from"]),
        ]


class SalaryComponent(TenantScopedModel):
    """Phase 1 Salary Component foundation (Earnings / Deductions)."""

    class ComponentType(models.TextChoices):
        EARNING = "Earning", "Earning"
        DEDUCTION = "Deduction", "Deduction"

    name = models.CharField(max_length=100)
    code = models.CharField(max_length=50)
    component_type = models.CharField(max_length=20, choices=ComponentType.choices)
    is_taxable = models.BooleanField(default=True)
    is_statutory = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "payroll_salary_components"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "code"], name="uq_salary_component_tenant_code")
        ]


class SalaryStructure(TenantScopedModel):
    """Phase 1 Salary Structure foundation."""

    class Frequency(models.TextChoices):
        MONTHLY = "Monthly", "Monthly"
        BIWEEKLY = "Bi-Weekly", "Bi-Weekly"
        WEEKLY = "Weekly", "Weekly"

    name = models.CharField(max_length=120)
    payroll_frequency = models.CharField(max_length=20, choices=Frequency.choices, default=Frequency.MONTHLY)
    default_tax_regime = models.CharField(
        max_length=10, choices=SalaryRecord.TaxRegime.choices, default=SalaryRecord.TaxRegime.NEW
    )
    components = models.ManyToManyField(SalaryComponent, blank=True, related_name="structures")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "payroll_salary_structures"
