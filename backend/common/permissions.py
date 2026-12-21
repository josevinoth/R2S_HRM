from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission

from apps.permissions.services import user_has_permission
from apps.subscriptions.models import Subscription
from apps.subscriptions.services import SubscriptionService


class IsSuperAdmin(BasePermission):
    """Allows access strictly to active SaaS Super Admin users."""

    message = "SaaS Super Admin privileges are required."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.status == "Active"
            and user.is_super_admin
        )


class IsTenantUser(BasePermission):
    """Allows access strictly to authenticated users with a verified active tenant."""

    message = "Active tenant membership is required."

    def has_permission(self, request, view):
        user = request.user
        tenant = getattr(request, "tenant", None)
        base_ok = bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.status == "Active"
            and not user.is_super_admin
            and tenant is not None
            and tenant.status == "Active"
        )
        if not base_ok:
            return False
        if Subscription.objects.filter(tenant=tenant).exists() and not SubscriptionService.has_active_access(tenant):
            raise PermissionDenied(
                "Your 14-day free trial or subscription has expired. Access is denied."
            )
        return True


class HasSubscriptionModule(BasePermission):
    """Enforces that the tenant's active subscription includes `view.required_module`."""

    message = "Your current subscription plan does not include this module."

    def has_permission(self, request, view):
        if not IsTenantUser().has_permission(request, view):
            return False
        module_code = getattr(view, "required_module", None)
        if not module_code:
            return True
        if not SubscriptionService.is_module_enabled(request.tenant, module_code):
            raise PermissionDenied(
                f"Module '{module_code}' is not enabled in your current subscription plan. Please upgrade."
            )
        return True


class HasTenantPermission(BasePermission):
    """
    Checks granular RBAC permission AND subscription module entitlement for the
    authenticated user within request.tenant.
    """

    message = "You do not have permission to perform this action."

    def has_permission(self, request, view):
        if not IsTenantUser().has_permission(request, view):
            return False

        module_code = getattr(view, "required_module", None)
        if module_code and not SubscriptionService.is_module_enabled(request.tenant, module_code):
            raise PermissionDenied(
                f"Module '{module_code}' is not enabled in your current subscription plan. Please upgrade."
            )

        perm_code = getattr(view, "required_permission", None)
        action_map = getattr(view, "action_permission_map", None)
        view_action = getattr(view, "action", None)
        perm_map = getattr(view, "permission_map", None)

        if action_map and view_action in action_map:
            perm_code = action_map[view_action]
        elif perm_map and request.method in perm_map:
            perm_code = perm_map[request.method]

        if not perm_code:
            return True

        if isinstance(perm_code, (list, tuple, set)):
            return any(user_has_permission(request.user, request.tenant, code) for code in perm_code)

        return user_has_permission(request.user, request.tenant, perm_code)

    def has_object_permission(self, request, view, obj):
        tenant = getattr(request, "tenant", None)
        if tenant is None:
            return False
        if hasattr(obj, "tenant_id") and obj.tenant_id != tenant.id:
            return False
        return True
