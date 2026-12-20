import os
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Tuple

from django.db import transaction
from django.utils import timezone

from apps.core.models import EmployeeRecord
from apps.subscriptions.models import (
    BillableEmployeePolicy,
    Invoice,
    Subscription,
    SubscriptionPlan,
)

DEFAULT_BILLABLE_STATUSES = ["Active", "Notice Period"]


class SubscriptionService:
    @staticmethod
    def calculate_amounts(plan: SubscriptionPlan, employee_count: int) -> Tuple[Decimal, Decimal]:
        """
        Compute monthly and annual subscription amounts using exact Decimal arithmetic.
        Example: 500 employees * 125.00/mo = 62,500.00/mo, 7,50,000.00/yr.
        """
        count = Decimal(str(employee_count))
        monthly = (plan.monthly_price_per_employee * count).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        annual = (plan.annual_price_per_employee * count * Decimal("12")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        return monthly, annual

    @staticmethod
    def get_billable_employee_count(tenant) -> int:
        policy = BillableEmployeePolicy.objects.filter(tenant=tenant).first()
        if policy and policy.billable_statuses:
            statuses = policy.billable_statuses
        else:
            global_policy = BillableEmployeePolicy.objects.filter(tenant__isnull=True).first()
            statuses = (
                global_policy.billable_statuses
                if (global_policy and global_policy.billable_statuses)
                else DEFAULT_BILLABLE_STATUSES
            )
        return EmployeeRecord.unscoped_objects.filter(
            tenant=tenant,
            employment_status__in=statuses,
        ).count()

    @staticmethod
    @transaction.atomic
    def create_subscription(
        *,
        tenant,
        plan: SubscriptionPlan,
        billing_cycle: str = Subscription.BillingCycle.MONTHLY,
        employee_count: int = 50,
        start_as_trial: bool = False,
        trial_days: int = None,
        grace_period_days: int = 7,
        enabled_modules_override: list = None,
    ) -> Subscription:
        today = timezone.now().date()
        effective_count = max(employee_count, plan.minimum_employee_count)
        monthly_amount, annual_amount = SubscriptionService.calculate_amounts(plan, effective_count)

        effective_trial_days = trial_days if trial_days is not None else plan.trial_days
        if start_as_trial and effective_trial_days > 0:
            trial_end = today + timedelta(days=effective_trial_days)
            end_date = trial_end
            sub_status = Subscription.Status.TRIAL
            payment_status = Subscription.PaymentStatus.PENDING
        else:
            trial_end = None
            duration_days = 365 if billing_cycle == Subscription.BillingCycle.ANNUAL else 30
            end_date = today + timedelta(days=duration_days)
            sub_status = Subscription.Status.ACTIVE
            payment_status = Subscription.PaymentStatus.PAID

        grace_end = end_date + timedelta(days=grace_period_days)

        sub = Subscription.objects.create(
            tenant=tenant,
            subscription_plan=plan,
            billing_cycle=billing_cycle,
            start_date=today,
            end_date=end_date,
            trial_end_date=trial_end,
            grace_period_days=grace_period_days,
            grace_period_end_date=grace_end,
            billing_employee_count=effective_count,
            monthly_amount=monthly_amount,
            annual_amount=annual_amount,
            subscription_status=sub_status,
            payment_status=payment_status,
            renewal_date=end_date,
            enabled_modules_override=list(enabled_modules_override or []),
        )
        return sub

    @staticmethod
    @transaction.atomic
    def change_plan(
        *,
        tenant,
        plan: SubscriptionPlan,
        billing_cycle: str = Subscription.BillingCycle.MONTHLY,
        employee_count: int = None,
        start_as_trial: bool = False,
    ) -> Subscription:
        Subscription.objects.filter(
            tenant=tenant,
            subscription_status__in=[Subscription.Status.ACTIVE, Subscription.Status.TRIAL],
        ).update(subscription_status=Subscription.Status.CANCELLED)

        target_count = int(employee_count) if employee_count else (tenant.employee_limit or plan.minimum_employee_count)
        effective_limit = max(target_count, plan.minimum_employee_count)
        if tenant.employee_limit != effective_limit:
            tenant.employee_limit = effective_limit
            tenant.save(update_fields=["employee_limit", "updated_at"])

        new_sub = SubscriptionService.create_subscription(
            tenant=tenant,
            plan=plan,
            billing_cycle=billing_cycle,
            employee_count=effective_limit,
            start_as_trial=start_as_trial,
        )
        SubscriptionService.generate_invoice(new_sub)
        return new_sub

    @staticmethod
    def check_and_expire_subscription(subscription: Subscription, as_of_date: date = None) -> Subscription:
        check_date = as_of_date or timezone.now().date()
        if subscription.subscription_status in (
            Subscription.Status.ACTIVE,
            Subscription.Status.TRIAL,
        ):
            grace_limit = subscription.grace_period_end_date or subscription.end_date
            if check_date > grace_limit:
                subscription.subscription_status = Subscription.Status.EXPIRED
                subscription.save(update_fields=["subscription_status", "updated_at"])
        return subscription

    @staticmethod
    def get_active_subscription(tenant):
        if not tenant:
            return None
        sub = (
            Subscription.objects.select_related("subscription_plan")
            .filter(tenant=tenant)
            .order_by("-created_at")
            .first()
        )
        if not sub:
            return None
        SubscriptionService.check_and_expire_subscription(sub)
        if sub.subscription_status in (Subscription.Status.ACTIVE, Subscription.Status.TRIAL):
            return sub
        return None

    @staticmethod
    def has_active_access(tenant) -> bool:
        if not tenant:
            return False
        return SubscriptionService.get_active_subscription(tenant) is not None

    @staticmethod
    def get_enabled_modules(tenant) -> list:
        sub = SubscriptionService.get_active_subscription(tenant)
        if not sub:
            return []
        return sub.resolved_enabled_modules

    @staticmethod
    def is_module_enabled(tenant, module_code: str) -> bool:
        return module_code in SubscriptionService.get_enabled_modules(tenant)

    @staticmethod
    def generate_invoice(subscription: Subscription) -> Invoice:
        today = timezone.now().date()
        is_annual = subscription.billing_cycle == Subscription.BillingCycle.ANNUAL
        unit_price = (
            subscription.subscription_plan.annual_price_per_employee
            if is_annual
            else subscription.subscription_plan.monthly_price_per_employee
        )
        subtotal = subscription.annual_amount if is_annual else subscription.monthly_amount
        gst_rate = Decimal("0.18")
        tax_amount = (subtotal * gst_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        total = subtotal + tax_amount
        inv_num = f"R2S-INV-{today.strftime('%Y%m')}-{subscription.tenant_id}-{subscription.id}"
        invoice, _ = Invoice.objects.get_or_create(
            invoice_number=inv_num,
            defaults={
                "tenant": subscription.tenant,
                "subscription": subscription,
                "billing_period_start": subscription.start_date,
                "billing_period_end": subscription.end_date,
                "employee_count": subscription.billing_employee_count,
                "unit_price": unit_price,
                "subtotal": subtotal,
                "tax_amount": tax_amount,
                "total_amount": total,
                "currency": subscription.tenant.currency or "INR",
                "status": Invoice.Status.ISSUED,
                "due_date": today + timedelta(days=15),
            },
        )
        return invoice


class RazorpayGatewayService:
    """
    Payment gateway integration foundation for Razorpay.
    Remains inactive unless RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET are configured.
    """

    @staticmethod
    def is_configured() -> bool:
        return bool(os.environ.get("RAZORPAY_KEY_ID") and os.environ.get("RAZORPAY_KEY_SECRET"))

    @staticmethod
    def create_order_stub(invoice: Invoice) -> dict:
        if not RazorpayGatewayService.is_configured():
            return {
                "configured": False,
                "message": "Razorpay credentials not configured. Live payments are disabled.",
                "invoice_number": invoice.invoice_number,
                "amount": str(invoice.total_amount),
                "currency": invoice.currency,
            }
        return {
            "configured": True,
            "invoice_number": invoice.invoice_number,
            "amount": str(invoice.total_amount),
            "currency": invoice.currency,
        }
