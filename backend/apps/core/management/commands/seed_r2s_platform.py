import os
from decimal import Decimal
from django.core.management.base import BaseCommand

from apps.accounts.models import User
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import BillableEmployeePolicy, SubscriptionPlan
from apps.tenants.models import PlatformConfiguration


class Command(BaseCommand):
    help = "Seed initial R2S HRMS Cloud platform data (RBAC, Plans, PlatformConfig, Super Admin)."

    def handle(self, *args, **options):
        seed_rbac_defaults()
        self.stdout.write(self.style.SUCCESS("Seeded RBAC permissions and system roles."))

        PlatformConfiguration.objects.get_or_create(
            pk=1,
            defaults={
                "platform_name": "R2S HRMS Cloud",
                "support_email": "support@r2shrms.com",
                "default_currency": "INR",
                "default_timezone": "Asia/Kolkata",
            },
        )

        BillableEmployeePolicy.objects.get_or_create(
            tenant=None,
            defaults={
                "billable_statuses": ["Active", "Notice Period"],
                "notes": "Default SaaS policy: Active and Notice Period employees are billable.",
            },
        )

        plans = [
            {
                "plan_code": "STARTER",
                "plan_name": "R2S Starter",
                "monthly_price_per_employee": Decimal("75.00"),
                "annual_price_per_employee": Decimal("65.00"),
                "minimum_employee_count": 10,
                "maximum_employee_count": 200,
                "trial_days": 14,
                "enabled_modules": ["CORE_HR", "ATTENDANCE", "LEAVE"],
                "storage_limit": 5120,
                "support_level": "Email Support",
            },
            {
                "plan_code": "GROWTH",
                "plan_name": "R2S Growth",
                "monthly_price_per_employee": Decimal("125.00"),
                "annual_price_per_employee": Decimal("105.00"),
                "minimum_employee_count": 50,
                "maximum_employee_count": 2000,
                "trial_days": 14,
                "enabled_modules": ["CORE_HR", "ATTENDANCE", "LEAVE", "PAYROLL", "DOCUMENTS", "REPORTS"],
                "storage_limit": 25600,
                "support_level": "Priority Business Support",
            },
            {
                "plan_code": "ENTERPRISE",
                "plan_name": "R2S Enterprise",
                "monthly_price_per_employee": Decimal("175.00"),
                "annual_price_per_employee": Decimal("150.00"),
                "minimum_employee_count": 200,
                "maximum_employee_count": 50000,
                "trial_days": 30,
                "enabled_modules": [
                    "CORE_HR", "ATTENDANCE", "LEAVE", "PAYROLL", "DOCUMENTS",
                    "RECRUITMENT", "PERFORMANCE", "EXPENSES", "REPORTS",
                    "ASSETS", "OFFBOARDING", "LEARNING",
                ],
                "storage_limit": 102400,
                "support_level": "Dedicated Account Manager & 24x7 SLA",
            },
        ]
        for p in plans:
            SubscriptionPlan.objects.update_or_create(plan_code=p["plan_code"], defaults=p)
        self.stdout.write(self.style.SUCCESS("Seeded Subscription Plans."))

        admin_email = os.environ.get("SAAS_SUPER_ADMIN_EMAIL", "superadmin@r2shrms.com")
        admin_pwd = os.environ.get("SAAS_SUPER_ADMIN_PASSWORD", "R2sAdmin@2026!")
        if not User.objects.filter(is_super_admin=True).exists():
            User.objects.create_superuser(
                email=admin_email,
                password=admin_pwd,
                first_name="R2S",
                last_name="SuperAdmin",
            )
            self.stdout.write(self.style.SUCCESS(f"Created Super Admin: {admin_email}"))
        else:
            self.stdout.write("Super Admin already exists.")
