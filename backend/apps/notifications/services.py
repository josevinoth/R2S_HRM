import logging
from django.conf import settings

from apps.notifications.models import Notification
from apps.notifications.tasks import send_email_notification_task

logger = logging.getLogger(__name__)


class NotificationService:
    @staticmethod
    def dispatch_email(
        *,
        recipient_email: str,
        subject: str,
        body: str,
        template_name: str = "generic",
        tenant_id: int = None,
    ):
        payload = {
            "recipient_email": recipient_email,
            "subject": subject,
            "body": body,
            "template_name": template_name,
            "tenant_id": tenant_id,
        }
        try:
            send_email_notification_task.delay(**payload)
        except Exception as exc:
            # Fallback to direct execution when Redis broker is unavailable in local dev
            logger.warning("Celery broker unavailable (%s); running email task inline.", exc)
            send_email_notification_task(**payload)

    @staticmethod
    def create_in_app(*, user, title: str, message: str, category: str = "System", tenant=None):
        return Notification.objects.create(
            tenant=tenant,
            user=user,
            title=title,
            message=message,
            category=category,
        )

    @staticmethod
    def send_account_activation(*, user, token: str, company_name: str, tenant_id: int = None):
        activation_url = f"{settings.FRONTEND_URL}/activate-account?token={token}"
        NotificationService.dispatch_email(
            recipient_email=user.email,
            subject=f"Activate your R2S HRMS Cloud account - {company_name}",
            body=(
                f"Hello {user.full_name},\n\n"
                f"Your account for {company_name} on R2S HRMS Cloud has been created.\n"
                f"Please activate your account and set your password using the link below:\n\n"
                f"{activation_url}\n\n"
                f"This link expires in 48 hours.\n"
            ),
            template_name="account_activation",
            tenant_id=tenant_id,
        )

    @staticmethod
    def send_trial_registration_welcome(
        *,
        user,
        company_name: str,
        tenant_code: str,
        trial_end_date,
        enabled_modules: list,
        tenant_id: int = None,
    ):
        login_url = f"{settings.FRONTEND_URL}/login"
        modules_str = ", ".join(enabled_modules) if enabled_modules else "CORE_HR"
        NotificationService.dispatch_email(
            recipient_email=user.email,
            subject=f"Welcome to R2S HRMS Cloud - 14-Day Free Trial Ready ({company_name})",
            body=(
                f"Hello {user.full_name},\n\n"
                f"Your company '{company_name}' ({tenant_code}) has been registered on R2S HRMS Cloud for a 14-day free trial.\n\n"
                f"Trial Valid Until: {trial_end_date}\n"
                f"Enabled Demo Modules: {modules_str}\n\n"
                f"Sign in directly using your registered email ({user.email}) and password:\n"
                f"{login_url}\n\n"
                f"After your 14-day trial expires, workspace access will pause until a subscription plan is activated.\n"
            ),
            template_name="trial_welcome",
            tenant_id=tenant_id,
        )

    @staticmethod
    def send_password_reset(*, user, token: str, tenant_id: int = None):
        reset_url = f"{settings.FRONTEND_URL}/reset-password?token={token}"
        NotificationService.dispatch_email(
            recipient_email=user.email,
            subject="R2S HRMS Cloud - Password Reset Request",
            body=(
                f"Hello {user.full_name},\n\n"
                f"We received a request to reset your password.\n"
                f"Reset your password here:\n\n{reset_url}\n\n"
                f"This link expires in 2 hours.\n"
            ),
            template_name="password_reset",
            tenant_id=tenant_id,
        )
