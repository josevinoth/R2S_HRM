from django.db import models
from apps.core.models import TenantScopedModel, TimeStampedModel


class Tenant(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "Pending", "Pending"
        ACTIVE = "Active", "Active"
        SUSPENDED = "Suspended", "Suspended"
        INACTIVE = "Inactive", "Inactive"

    tenant_code = models.CharField(max_length=32, unique=True, db_index=True)
    company_name = models.CharField(max_length=255)
    legal_company_name = models.CharField(max_length=255, blank=True)
    company_logo = models.ImageField(upload_to="tenant_logos/", null=True, blank=True)
    company_email = models.EmailField()
    company_phone = models.CharField(max_length=30, blank=True)
    registered_address = models.TextField(blank=True)
    country = models.CharField(max_length=100, default="India")
    state = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    pincode = models.CharField(max_length=20, blank=True)
    timezone = models.CharField(max_length=64, default="Asia/Kolkata")
    currency = models.CharField(max_length=10, default="INR")
    date_format = models.CharField(max_length=32, default="DD/MM/YYYY")
    financial_year_start = models.CharField(max_length=20, default="April")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    employee_limit = models.PositiveIntegerField(default=500)

    class Meta:
        db_table = "saas_tenants"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.company_name} ({self.tenant_code})"


class Branch(TenantScopedModel):
    """Foundation model for company branch settings."""

    name = models.CharField(max_length=150)
    code = models.CharField(max_length=30)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, default="India")
    is_head_office = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "company_branches"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "code"], name="uq_branch_tenant_code")
        ]

    def __str__(self):
        return f"{self.name} ({self.code})"


class PlatformConfiguration(TimeStampedModel):
    """Central SaaS platform configuration (accessible only to SaaS Super Admin)."""

    platform_name = models.CharField(max_length=150, default="R2S HRMS Cloud")
    support_email = models.EmailField(default="support@r2shrms.com")
    default_currency = models.CharField(max_length=10, default="INR")
    default_timezone = models.CharField(max_length=64, default="Asia/Kolkata")
    maintenance_mode = models.BooleanField(default=False)
    max_failed_login_attempts = models.PositiveIntegerField(default=5)
    lockout_minutes = models.PositiveIntegerField(default=15)
    razorpay_enabled = models.BooleanField(default=False)
    settings_json = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "saas_platform_configuration"

    def __str__(self):
        return self.platform_name
