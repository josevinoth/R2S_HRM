from datetime import timedelta
from celery import shared_task
from django.utils import timezone

from apps.accounts.models import TenantMembership
from apps.employees.models import Employee, EmployeeDocument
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


@shared_task
def run_hr_daily_reminders_task(tenant_id: int = None):
    """
    Scheduled Celery task for Birthday, Work Anniversary, Probation Completion,
    and Employee Document Expiry in-app notifications per active tenant.
    """
    today = timezone.now().date()
    probation_cutoff = today + timedelta(days=7)
    doc_cutoff = today + timedelta(days=15)

    tenants = Tenant.objects.filter(status=Tenant.Status.ACTIVE)
    if tenant_id is not None:
        tenants = tenants.filter(pk=tenant_id)

    alerts_created = 0
    for tenant in tenants:
        with tenant_context(tenant.id):
            admins = list(
                TenantMembership.objects.select_related("user")
                .filter(tenant=tenant, is_active=True)
                .values_list("user", flat=True)
            )
            admin_users = list(
                m.user
                for m in TenantMembership.objects.select_related("user").filter(
                    tenant=tenant,
                    is_active=True,
                    user__user_roles__tenant=tenant,
                    user__user_roles__role__code__in=["COMPANY_ADMIN", "HR_ADMIN"],
                ).distinct()
            )
            _ = admins

            # 1. Birthdays & Work Anniversaries
            active_emps = Employee.objects.filter(tenant=tenant).exclude(
                employment_status__in=[Employee.EmploymentStatus.TERMINATED, Employee.EmploymentStatus.INACTIVE]
            ).select_related("user")
            for emp in active_emps:
                if emp.date_of_birth and emp.date_of_birth.month == today.month and emp.date_of_birth.day == today.day:
                    if emp.user:
                        NotificationService.create_in_app(
                            user=emp.user,
                            tenant=tenant,
                            title="Happy Birthday!",
                            message=f"Warm birthday wishes from {tenant.company_name}, {emp.first_name}!",
                            category="Birthday",
                        )
                        alerts_created += 1
                    for au in admin_users:
                        NotificationService.create_in_app(
                            user=au,
                            tenant=tenant,
                            title=f"Birthday Today: {emp.full_name}",
                            message=f"{emp.full_name} ({emp.employee_code}) has a birthday today.",
                            category="Birthday",
                        )
                        alerts_created += 1

                if emp.date_of_joining and emp.date_of_joining.month == today.month and emp.date_of_joining.day == today.day:
                    years = today.year - emp.date_of_joining.year
                    if years >= 1:
                        for au in admin_users:
                            NotificationService.create_in_app(
                                user=au,
                                tenant=tenant,
                                title=f"Work Anniversary: {emp.full_name}",
                                message=f"{emp.full_name} completes {years} year(s) with {tenant.company_name} today!",
                                category="Anniversary",
                            )
                            alerts_created += 1

                if (
                    emp.employment_status == Employee.EmploymentStatus.PROBATION
                    and emp.probation_end_date
                    and emp.probation_end_date <= probation_cutoff
                ):
                    for au in admin_users:
                        NotificationService.create_in_app(
                            user=au,
                            tenant=tenant,
                            title=f"Probation Due: {emp.full_name}",
                            message=f"{emp.full_name} probation ends on {emp.probation_end_date}.",
                            category="Probation",
                        )
                        alerts_created += 1

            # 2. Expiring Documents
            exp_docs = EmployeeDocument.objects.filter(
                tenant=tenant,
                expiry_date__isnull=False,
                expiry_date__gte=today,
                expiry_date__lte=doc_cutoff,
            ).select_related("employee", "employee__user")
            for doc in exp_docs:
                if doc.employee.user:
                    NotificationService.create_in_app(
                        user=doc.employee.user,
                        tenant=tenant,
                        title=f"Document Expiring: {doc.title}",
                        message=f"Your document '{doc.title}' expires on {doc.expiry_date}. Please upload an updated copy.",
                        category="Document",
                    )
                    alerts_created += 1
                for au in admin_users:
                    NotificationService.create_in_app(
                        user=au,
                        tenant=tenant,
                        title=f"Document Expiry Alert: {doc.employee.full_name}",
                        message=f"'{doc.title}' for {doc.employee.employee_code} expires on {doc.expiry_date}.",
                        category="Document",
                    )
                    alerts_created += 1

    return {"alerts_created": alerts_created}
