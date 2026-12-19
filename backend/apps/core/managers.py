from django.db import models

from common.tenant_context import get_current_tenant_id, is_tenant_scope_bypassed


class TenantAwareQuerySet(models.QuerySet):
    def for_tenant(self, tenant_id: int):
        return self.filter(tenant_id=tenant_id)


class TenantAwareManager(models.Manager):
    """
    Default manager for all tenant-scoped models.
    Never silently falls back to unscoped querysets: if no tenant context is
    active (and platform_unscoped_context is not explicitly active), returns .none().
    """

    def get_queryset(self):
        qs = TenantAwareQuerySet(self.model, using=self._db)
        if is_tenant_scope_bypassed():
            return qs
        tenant_id = get_current_tenant_id()
        if tenant_id is None:
            return qs.none()
        return qs.filter(tenant_id=tenant_id)

    def for_tenant(self, tenant_id: int):
        return TenantAwareQuerySet(self.model, using=self._db).filter(tenant_id=tenant_id)
