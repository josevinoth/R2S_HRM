from contextlib import contextmanager
from contextvars import ContextVar
from typing import Optional

from django.db import connection

_current_tenant_id: ContextVar[Optional[int]] = ContextVar("current_tenant_id", default=None)
_bypass_tenant_scope: ContextVar[bool] = ContextVar("bypass_tenant_scope", default=False)


def get_current_tenant_id() -> Optional[int]:
    return _current_tenant_id.get()


def is_tenant_scope_bypassed() -> bool:
    return _bypass_tenant_scope.get()


def set_pg_rls_tenant(tenant_id: Optional[int]) -> None:
    """
    Set transaction-local PostgreSQL session variable `app.current_tenant_id`.
    Uses `set_config(..., is_local=True)` so connection pooling cannot leak
    tenant context across transactions or requests.
    """
    if connection.vendor != "postgresql":
        return
    value = str(tenant_id) if tenant_id is not None else ""
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('app.current_tenant_id', %s, true)", [value])


def set_current_tenant_id(tenant_id: Optional[int], apply_rls: bool = True) -> None:
    _current_tenant_id.set(tenant_id)
    if apply_rls:
        set_pg_rls_tenant(tenant_id)


def clear_tenant_context() -> None:
    _current_tenant_id.set(None)
    _bypass_tenant_scope.set(False)
    set_pg_rls_tenant(None)


@contextmanager
def tenant_context(tenant_id: Optional[int]):
    """
    Context manager for services and Celery background tasks to bind execution
    to an explicit tenant_id and restore previous context on exit.
    """
    token = _current_tenant_id.set(tenant_id)
    try:
        set_pg_rls_tenant(tenant_id)
        yield
    finally:
        _current_tenant_id.reset(token)
        set_pg_rls_tenant(_current_tenant_id.get())


@contextmanager
def platform_unscoped_context():
    """
    Explicit opt-in context for Super Admin platform-level operations.
    Never used silently; must be invoked intentionally.
    """
    token = _bypass_tenant_scope.set(True)
    if connection.vendor == "postgresql":
        with connection.cursor() as cursor:
            cursor.execute("SELECT set_config('app.bypass_rls', 'on', true)")
    try:
        yield
    finally:
        _bypass_tenant_scope.reset(token)
        if connection.vendor == "postgresql":
            with connection.cursor() as cursor:
                cursor.execute("SELECT set_config('app.bypass_rls', '', true)")
