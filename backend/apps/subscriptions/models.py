from decimal import Decimal
from django.db import models
from apps.core.models import TimeStampedModel


class SubscriptionPlan(TimeStampedModel):
    plan_name = models.CharField(max_length=120)
    plan_code = models.CharField(max_length=40, unique=True, db_index=True)
    monthly_price_per_employee = models.DecimalField(max_digits=10, decimal_places=2)
    annual_price_per_employee = models.DecimalField(max_digits=10, decimal_places=2)
    minimum_employee_count = models.PositiveIntegerField(default=10)
    maximum_employee_count = models.PositiveIntegerField(default=5000)
    trial_days = models.PositiveIntegerField(default=14)
    enabled_modules = models.JSONField(default=list)
    storage_limit = models.PositiveIntegerField(default=10240, help_text="Storage limit in MB")
    support_level = models.CharField(max_length=80, default="Standard Business Support")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "saas_subscription_plans"
        ordering = ["monthly_price_per_employee"]

    def __str__(self):
        return f"{self.plan_name} ({self.plan_code})"


class Subscription(TimeStampedModel):
    class BillingCycle(models.TextChoices):
        MONTHLY = "Monthly", "Monthly"
        ANNUAL = "Annual", "Annual"

    class Status(models.TextChoices):
        TRIAL = "Trial", "Trial"
        ACTIVE = "Active", "Active"
        EXPIRED = "Expired", "Expired"
        SUSPENDED = "Suspended", "Suspended"
        CANCELLED = "Cancelled", "Cancelled"

    class PaymentStatus(models.TextChoices):
        PENDING = "Pending", "Pending"
        PAID = "Paid", "Paid"
        FAILED = "Failed", "Failed"
        REFUNDED = "Refunded", "Refunded"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="subscriptions")
    subscription_plan = models.ForeignKey(
        SubscriptionPlan, on_delete=models.PROTECT, related_name="subscriptions"
    )
    billing_cycle = models.CharField(
        max_length=20, choices=BillingCycle.choices, default=BillingCycle.MONTHLY
    )
    start_date = models.DateField()
    end_date = models.DateField()
    trial_end_date = models.DateField(null=True, blank=True)
    grace_period_days = models.PositiveIntegerField(default=7)
    grace_period_end_date = models.DateField(null=True, blank=True)
    billing_employee_count = models.PositiveIntegerField(default=10)
    monthly_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    annual_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    subscription_status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.TRIAL, db_index=True
    )
    payment_status = models.CharField(
        max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.PENDING
    )
    renewal_date = models.DateField(null=True, blank=True)
    enabled_modules_override = models.JSONField(
        default=list,
        blank=True,
        help_text="Optional custom module list for trial or custom subscriptions.",
    )

    class Meta:
        db_table = "saas_subscriptions"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "subscription_status"]),
            models.Index(fields=["end_date"]),
        ]

    @property
    def resolved_enabled_modules(self):
        return list(self.enabled_modules_override or self.subscription_plan.enabled_modules or [])

    def __str__(self):
        return f"{self.tenant.tenant_code} - {self.subscription_plan.plan_code} ({self.subscription_status})"


class BillableEmployeePolicy(TimeStampedModel):
    """
    Configurable policy defining which EmployeeRecord statuses count toward
    subscription billing. Defaults to Active and Notice Period.
    """

    tenant = models.OneToOneField(
        "tenants.Tenant", on_delete=models.CASCADE, null=True, blank=True, related_name="billable_policy"
    )
    billable_statuses = models.JSONField(default=list)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "saas_billable_employee_policies"


class Invoice(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "Draft", "Draft"
        ISSUED = "Issued", "Issued"
        PAID = "Paid", "Paid"
        OVERDUE = "Overdue", "Overdue"
        VOID = "Void", "Void"

    invoice_number = models.CharField(max_length=50, unique=True)
    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="invoices")
    subscription = models.ForeignKey(Subscription, on_delete=models.PROTECT, related_name="invoices")
    billing_period_start = models.DateField()
    billing_period_end = models.DateField()
    employee_count = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2)
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    total_amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=10, default="INR")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ISSUED)
    issued_at = models.DateTimeField(auto_now_add=True)
    due_date = models.DateField()
    paid_at = models.DateTimeField(null=True, blank=True)
    payment_reference = models.CharField(max_length=100, blank=True)
    payment_method = models.CharField(max_length=40, blank=True)

    class Meta:
        db_table = "saas_invoices"
        ordering = ["-issued_at"]


class PaymentTransaction(TimeStampedModel):
    class Gateway(models.TextChoices):
        RAZORPAY = "RAZORPAY", "Razorpay"
        MANUAL = "MANUAL", "Manual / Offline"

    class Status(models.TextChoices):
        CREATED = "Created", "Created"
        AUTHORIZED = "Authorized", "Authorized"
        CAPTURED = "Captured", "Captured"
        FAILED = "Failed", "Failed"

    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="payment_transactions")
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="transactions")
    gateway = models.CharField(max_length=20, choices=Gateway.choices, default=Gateway.RAZORPAY)
    gateway_order_id = models.CharField(max_length=120, blank=True)
    gateway_payment_id = models.CharField(max_length=120, blank=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=10, default="INR")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.CREATED)

    class Meta:
        db_table = "saas_payment_transactions"
        ordering = ["-created_at"]
