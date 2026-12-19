from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from apps.notifications.models import EmailNotificationLog
from common.tenant_context import get_current_tenant_id, tenant_context


@shared_task(bind=True, max_retries=3)
def send_email_notification_task(
    self,
    *,
    recipient_email: str,
    subject: str,
    body: str,
    template_name: str = "generic",
    tenant_id: int = None,
):
    """
    Celery task that executes strictly within the supplied tenant_id context.
    """
    with tenant_context(tenant_id):
        # Verify tenant context is preserved inside background worker
        active_tid = get_current_tenant_id()
        log = EmailNotificationLog.objects.create(
            tenant_id=active_tid,
            recipient_email=recipient_email,
            subject=subject,
            template_name=template_name,
            status=EmailNotificationLog.Status.QUEUED,
        )
        try:
            send_mail(
                subject=subject,
                message=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient_email],
                fail_silently=False,
            )
            log.status = EmailNotificationLog.Status.SENT
            log.sent_at = timezone.now()
            log.save(update_fields=["status", "sent_at", "updated_at"])
            return {"status": "sent", "tenant_id": active_tid, "log_id": log.id}
        except Exception as exc:
            log.status = EmailNotificationLog.Status.FAILED
            log.error_message = str(exc)
            log.save(update_fields=["status", "error_message", "updated_at"])
            raise
