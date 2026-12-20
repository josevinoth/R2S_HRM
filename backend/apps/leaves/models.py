from decimal import Decimal
from django.db import models

from apps.core.models import TenantScopedModel


class LeaveType(TenantScopedModel):
    class AccrualType(models.TextChoices):
        ANNUAL = "Annual", "Annual Upfront"
        MONTHLY = "Monthly", "Monthly Accrual"
        NONE = "None", "No Accrual / Ad-hoc"

    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20)
    annual_quota = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("12.00"))
    accrual_type = models.CharField(max_length=20, choices=AccrualType.choices, default=AccrualType.ANNUAL)
    carry_forward_allowed = models.BooleanField(default=False)
    max_carry_forward = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    is_paid = models.BooleanField(default=True)
    requires_approval = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "lv_types"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "code"], name="uq_lv_type_tenant_code")
        ]

    def __str__(self):
        return f"{self.name} ({self.code})"


class LeaveBalance(TenantScopedModel):
    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="leave_balances"
    )
    leave_type = models.ForeignKey(LeaveType, on_delete=models.CASCADE, related_name="balances")
    year = models.PositiveIntegerField(db_index=True)
    allocated = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("0.00"))
    carried_forward = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("0.00"))
    used = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("0.00"))
    pending = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("0.00"))

    class Meta:
        db_table = "lv_balances"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "employee", "leave_type", "year"],
                name="uq_lv_balance_tenant_emp_type_year",
            )
        ]

    @property
    def available(self) -> Decimal:
        return (self.allocated + self.carried_forward) - (self.used + self.pending)


class LeaveRequest(TenantScopedModel):
    class Status(models.TextChoices):
        PENDING = "Pending", "Pending"
        APPROVED = "Approved", "Approved"
        REJECTED = "Rejected", "Rejected"
        CANCELLED = "Cancelled", "Cancelled"

    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="leave_requests"
    )
    leave_type = models.ForeignKey(LeaveType, on_delete=models.PROTECT, related_name="requests")
    start_date = models.DateField(db_index=True)
    end_date = models.DateField()
    is_half_day = models.BooleanField(default=False)
    total_days = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("1.00"))
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    approved_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="approved_leaves"
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)

    class Meta:
        db_table = "lv_requests"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["tenant", "status", "start_date"])]


class CompOffRequest(TenantScopedModel):
    class Status(models.TextChoices):
        PENDING = "Pending", "Pending"
        APPROVED = "Approved", "Approved"
        REJECTED = "Rejected", "Rejected"

    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="comp_off_requests"
    )
    worked_date = models.DateField(db_index=True)
    hours_worked = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("8.00"))
    days_credited = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal("1.00"))
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    reviewed_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_comp_offs"
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "lv_comp_offs"
        ordering = ["-worked_date", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "employee", "worked_date"],
                name="uq_lv_compoff_tenant_emp_date",
            )
        ]
