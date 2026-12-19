from datetime import timedelta
from celery import shared_task
from django.utils import timezone

from apps.accounts.models import TenantMembership
from apps.notifications.services import NotificationService
from apps.subscriptions.models import Subscription
from apps.subscriptions.services import SubscriptionService
from apps.tenants.models import Tenant
from common.tenant_context import tenant_context


@shared_task
def check_expiring_subscriptions_task(days_ahead: int = 7):
    """
    Scheduled task that iterates active tenants inside isolated tenant_context
    and creates renewal alerts or marks expired subscriptions.
    """
    today = timezone.now().date()
    cutoff = today + timedelta(days=days_ahead)
    processed = 0

    for tenant in Tenant.objects.filter(status=Tenant.Status.ACTIVE):
        with tenant_context(tenant.id):
            subs = Subscription.objects.filter(
                tenant=tenant,
                subscription_status__in=[Subscription.Status.ACTIVE, Subscription.Status.TRIAL],
            )
            for sub in subs:
                SubscriptionService.check_and_expire_subscription(sub, as_of_date=today)
                if sub.subscription_status != Subscription.Status.EXPIRED and sub.end_date <= cutoff:
                    admins = TenantMembership.objects.select_related("user").filter(
                        tenant=tenant, is_active=True
                    )
                    for m in admins:
                        NotificationService.create_in_app(
                            user=m.user,
                            tenant=tenant,
                            title="Subscription Renewal Reminder",
                            message=f"Your {sub.subscription_plan.plan_name} subscription renews/expires on {sub.end_date}.",
                            category="Subscription",
                        )
                processed += 1
    return {"processed": processed}
