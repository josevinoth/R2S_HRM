from typing import Any, Dict, Optional
from apps.audit.models import AuditLog

SENSITIVE_KEYS = {
    "password", "new_password", "old_password", "token", "access", "refresh",
    "secret", "bank_account", "ifsc", "salary", "ctc", "basic_monthly", "pan", "aadhaar",
}


def _sanitize_details(data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if not data:
        return {}
    cleaned = {}
    for k, v in data.items():
        if any(s in str(k).lower() for s in SENSITIVE_KEYS):
            cleaned[k] = "[REDACTED]"
        elif isinstance(v, dict):
            cleaned[k] = _sanitize_details(v)
        else:
            cleaned[k] = v
    return cleaned


def get_client_ip(request) -> Optional[str]:
    if request is None:
        return None
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


class AuditService:
    @staticmethod
    def log(
        *,
        action: str,
        module: str,
        user=None,
        tenant=None,
        request=None,
        ip_address: Optional[str] = None,
        record_reference: str = "",
        success: bool = True,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditLog:
        resolved_ip = ip_address or get_client_ip(request)
        resolved_user = user if (user and getattr(user, "is_authenticated", False)) else None
        return AuditLog.objects.create(
            user=resolved_user,
            tenant=tenant,
            action=action,
            module=module,
            ip_address=resolved_ip,
            record_reference=str(record_reference)[:150],
            success=success,
            details=_sanitize_details(details),
        )
