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

    @staticmethod
    def send_candidate_offer(*, offer, candidate, company_name: str):
        accept_url = f"{settings.FRONTEND_URL}/offer-acceptance?token={offer.offer_token}"
        monthly_gross = offer.monthly_gross_fixed
        bonus_line = (
            f"One-Time Joining Bonus: ₹{offer.joining_bonus:,.2f}\n"
            if offer.joining_bonus and offer.joining_bonus > 0
            else ""
        )
        var_line = (
            f"Annual Variable / Performance Pay: ₹{offer.variable_pay_annual:,.2f}\n"
            if offer.variable_pay_annual and offer.variable_pay_annual > 0
            else ""
        )
        NotificationService.dispatch_email(
            recipient_email=candidate.email,
            subject=f"Employment Offer Letter from {company_name} — {offer.offered_role_title} ({offer.offer_number})",
            body=(
                f"Dear {candidate.full_name},\n\n"
                f"Congratulations! {company_name} is pleased to extend an offer of employment for the position of "
                f"{offer.offered_role_title}.\n\n"
                f"Offer Reference: {offer.offer_number}\n"
                f"Annual CTC: ₹{offer.ctc_annual:,.2f}\n"
                f"Monthly Gross Fixed: ₹{monthly_gross:,.2f}\n"
                f"{var_line}{bonus_line}"
                f"Proposed Joining Date: {offer.proposed_joining_date}\n"
                f"Offer Valid Until: {offer.offer_valid_until}\n\n"
                f"Please review the full itemized compensation breakup and accept or respond to your offer using the link below:\n\n"
                f"{accept_url}\n\n"
                f"Warm regards,\n"
                f"Human Resources Team — {company_name}\n"
            ),
            template_name="candidate_offer",
            tenant_id=offer.tenant_id,
        )
        return accept_url

    @staticmethod
    def notify_hr_offer_response(*, offer, candidate, decision: str):
        from apps.accounts.models import TenantMembership
        from apps.permissions.services import user_has_permission

        tenant = offer.tenant
        recruiter_ids = set()
        recipients = []

        candidates_to_notify = []
        if offer.released_by_id:
            candidates_to_notify.append(offer.released_by)
        if candidate.job_posting and candidate.job_posting.posted_by_id:
            candidates_to_notify.append(candidate.job_posting.posted_by)

        for m in TenantMembership.objects.select_related("user").filter(tenant=tenant, is_active=True):
            u = m.user
            if u.is_active and (
                user_has_permission(u, tenant, "manage_recruitment")
                or user_has_permission(u, tenant, "add_employee")
            ):
                candidates_to_notify.append(u)

        for u in candidates_to_notify:
            if u and u.id not in recruiter_ids and u.is_active:
                recruiter_ids.add(u.id)
                recipients.append(u)

        status_label = "Accepted" if decision == "Accepted" else "Declined"
        title = f"Offer {status_label}: {candidate.full_name} ({offer.offer_number})"
        message = (
            f"{candidate.full_name} has {status_label.lower()} the offer for {offer.offered_role_title} "
            f"(CTC ₹{offer.ctc_annual:,.2f}/yr, DOJ {offer.proposed_joining_date}). "
            + (
                "Ready for HR onboarding & salary setup."
                if decision == "Accepted"
                else f"Remarks: {offer.candidate_remarks or 'No remarks provided.'}"
            )
        )
        for u in recipients:
            NotificationService.create_in_app(
                user=u,
                title=title,
                message=message,
                category="Recruitment",
                tenant=tenant,
            )

        primary_email = (
            (offer.released_by.email if offer.released_by_id else None)
            or (recipients[0].email if recipients else None)
            or tenant.company_email
        )
        if primary_email:
            portal_url = f"{settings.FRONTEND_URL}/company/recruitment/tracking"
            NotificationService.dispatch_email(
                recipient_email=primary_email,
                subject=f"[Action Required] {title}",
                body=(
                    f"Hello HR Team,\n\n"
                    f"{message}\n\n"
                    f"Open Applicant Tracking to proceed with HR onboarding & compensation setup:\n"
                    f"{portal_url}\n"
                ),
                template_name="offer_response_hr",
                tenant_id=tenant.id,
            )
