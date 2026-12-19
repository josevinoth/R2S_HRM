from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
from rest_framework_simplejwt.authentication import JWTAuthentication

from apps.accounts.models import TenantMembership
from common.tenant_context import set_current_tenant_id


class TenantAwareJWTAuthentication(JWTAuthentication):
    """
    Authenticates JWT and resolves the active tenant strictly from server-side
    TenantMembership records. Never trusts a client-supplied tenant ID without
    verifying active membership.
    """

    def authenticate(self, request):
        result = super().authenticate(request)
        if result is None:
            return None

        user, validated_token = result

        if not user.is_active or user.status != "Active":
            raise AuthenticationFailed("User account is not active.")

        # Super Admin operates at platform level
        if user.is_super_admin:
            request.tenant = None
            set_current_tenant_id(None)
            return user, validated_token

        # Customer user: resolve tenant from server-side membership
        requested_tenant_id = request.headers.get("X-Tenant-ID")
        memberships = TenantMembership.objects.select_related("tenant").filter(
            user=user,
            is_active=True,
        )

        if requested_tenant_id:
            try:
                tid = int(requested_tenant_id)
            except (TypeError, ValueError):
                raise PermissionDenied("Invalid tenant identifier.")
            membership = memberships.filter(tenant_id=tid).first()
            if not membership:
                raise PermissionDenied("You do not have access to the requested tenant.")
        else:
            # Use token tenant_id claim if present, otherwise default membership
            token_tid = validated_token.get("tenant_id")
            if token_tid:
                membership = memberships.filter(tenant_id=token_tid).first()
            else:
                membership = memberships.filter(is_default=True).first() or memberships.first()

        if not membership:
            raise PermissionDenied("No active tenant membership found for this user.")

        if membership.tenant.status != "Active":
            raise PermissionDenied(
                f"Company account is currently {membership.tenant.status}. Access denied."
            )

        request.tenant = membership.tenant
        set_current_tenant_id(membership.tenant_id)
        return user, validated_token
