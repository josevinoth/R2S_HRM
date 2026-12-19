from django.db import transaction
from common.tenant_context import clear_tenant_context, get_current_tenant_id, set_pg_rls_tenant


class TenantContextMiddleware:
    """
    Ensures every HTTP request starts with a clean tenant context and clears
    context on completion so connection pooling or thread/async reuse never
    leaks tenant state between requests.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        clear_tenant_context()
        request.tenant = None
        try:
            with transaction.atomic():
                response = self.get_response(request)
                # Ensure RLS variable is cleared before returning connection
                if get_current_tenant_id() is not None:
                    set_pg_rls_tenant(None)
                return response
        finally:
            clear_tenant_context()
