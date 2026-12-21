from decimal import Decimal
from django.db import models

from apps.core.models import TenantScopedModel


class Asset(TenantScopedModel):
    class Category(models.TextChoices):
        LAPTOP = "Laptop", "Laptop / Desktop"
        MONITOR = "Monitor", "Monitor"
        MOBILE = "Mobile", "Mobile / SIM"
        ID_CARD = "ID Card", "Access / ID Card"
        LICENSE = "Software License", "Software License"
        OTHER = "Other", "Other"

    class Status(models.TextChoices):
        AVAILABLE = "Available", "Available"
        ASSIGNED = "Assigned", "Assigned"
        MAINTENANCE = "Under Maintenance", "Under Maintenance"
        RETIRED = "Retired", "Retired"

    asset_tag = models.CharField(max_length=50)
    name = models.CharField(max_length=150)
    category = models.CharField(max_length=30, choices=Category.choices, default=Category.LAPTOP)
    make = models.CharField(max_length=100, blank=True)
    model_name = models.CharField(max_length=100, blank=True)
    serial_number = models.CharField(max_length=100, blank=True)
    purchase_date = models.DateField(null=True, blank=True)
    purchase_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    assigned_to = models.ForeignKey(
        "employees.Employee", on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_assets"
    )
    assigned_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.AVAILABLE, db_index=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "ent_assets"
        ordering = ["asset_tag"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "asset_tag"], name="uq_ent_asset_tenant_tag")
        ]

    def __str__(self):
        return f"{self.asset_tag} - {self.name}"


class ExitRequest(TenantScopedModel):
    class Status(models.TextChoices):
        SUBMITTED = "Submitted", "Submitted"
        APPROVED = "Approved", "Approved"
        CLEARANCE = "Clearance In Progress", "Clearance In Progress"
        SETTLED = "Settled", "Settled"
        WITHDRAWN = "Withdrawn", "Withdrawn"

    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="exit_requests"
    )
    resignation_date = models.DateField()
    last_working_day = models.DateField()
    notice_period_days = models.PositiveIntegerField(default=30)
    reason = models.TextField()
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.SUBMITTED, db_index=True)
    approved_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="approved_exits"
    )
    clearance_completed = models.BooleanField(default=False)
    leave_encashment_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    gratuity_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    deductions_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    fnf_net_payable = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    settlement_remarks = models.TextField(blank=True)

    class Meta:
        db_table = "ent_exit_requests"
        ordering = ["-created_at"]


class Announcement(TenantScopedModel):
    class Priority(models.TextChoices):
        INFO = "Info", "Info"
        IMPORTANT = "Important", "Important"
        URGENT = "Urgent", "Urgent"

    title = models.CharField(max_length=200)
    content = models.TextField()
    priority = models.CharField(max_length=20, choices=Priority.choices, default=Priority.INFO)
    published_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="announcements"
    )
    expires_on = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "ent_announcements"
        ordering = ["-created_at"]


class CompanyPolicy(TenantScopedModel):
    title = models.CharField(max_length=200)
    code = models.CharField(max_length=40)
    version = models.CharField(max_length=20, default="1.0")
    category = models.CharField(max_length=80, default="HR Policy")
    content = models.TextField()
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "ent_policies"
        ordering = ["title"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "code", "version"], name="uq_ent_policy_tenant_code_ver")
        ]

    def __str__(self):
        return f"{self.title} v{self.version}"


class PolicyAcknowledgement(TenantScopedModel):
    policy = models.ForeignKey(CompanyPolicy, on_delete=models.CASCADE, related_name="acknowledgements")
    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="policy_acknowledgements"
    )
    acknowledged_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        db_table = "ent_policy_acks"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "policy", "employee"], name="uq_ent_ack_tenant_policy_emp"
            )
        ]
