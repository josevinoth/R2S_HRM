from django.db import models
from apps.core.models import TimeStampedModel


class Permission(TimeStampedModel):
    code = models.CharField(max_length=100, unique=True, db_index=True)
    name = models.CharField(max_length=150)
    module = models.CharField(max_length=80)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "rbac_permissions"
        ordering = ["module", "code"]

    def __str__(self):
        return self.code


class Role(TimeStampedModel):
    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="custom_roles",
        help_text="Null for platform-wide system role templates; set for customer custom roles.",
    )
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=80)
    description = models.TextField(blank=True)
    is_system_role = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "rbac_roles"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "code"],
                name="uq_role_tenant_code",
                nulls_distinct=False,
            )
        ]

    def __str__(self):
        scope = self.tenant.tenant_code if self.tenant_id else "SYSTEM"
        return f"{self.name} ({scope})"


class RolePermission(TimeStampedModel):
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="role_permissions")
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE, related_name="role_permissions")

    class Meta:
        db_table = "rbac_role_permissions"
        constraints = [
            models.UniqueConstraint(fields=["role", "permission"], name="uq_role_permission")
        ]


class UserRole(TimeStampedModel):
    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="user_roles")
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="user_roles")
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="user_assignments")
    assigned_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_roles"
    )

    class Meta:
        db_table = "rbac_user_roles"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "user", "role"], name="uq_user_tenant_role")
        ]
        indexes = [
            models.Index(fields=["tenant", "user"]),
        ]


class UserAccessLog(models.Model):
    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, null=True, blank=True)
    user = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True)
    permission_code = models.CharField(max_length=100)
    endpoint = models.CharField(max_length=255)
    method = models.CharField(max_length=10)
    granted = models.BooleanField(default=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "rbac_user_access_logs"
        ordering = ["-timestamp"]
