from datetime import timedelta
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import AccountToken, TenantMembership, User
from apps.audit.services import AuditService
from apps.notifications.services import NotificationService
from apps.permissions.models import Role, UserRole
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import Subscription, SubscriptionPlan
from apps.subscriptions.services import SubscriptionService
from apps.tenants.models import Branch, Tenant


def generate_unique_tenant_code(company_name: str) -> str:
    prefix = "".join(ch for ch in company_name.upper() if ch.isalnum())[:4] or "COMP"
    seq = Tenant.objects.count() + 1
    while True:
        code = f"R2S-{prefix}-{seq:04d}"
        if not Tenant.objects.filter(tenant_code=code).exists():
            return code
        seq += 1


class TenantRegistrationService:
    @staticmethod
    @transaction.atomic
    def register_customer(
        *,
        company_data: dict,
        admin_data: dict,
        plan_id: int,
        billing_cycle: str = Subscription.BillingCycle.MONTHLY,
        employee_limit: int = 500,
        start_as_trial: bool = False,
        activate_immediately: bool = True,
        performed_by=None,
        request=None,
    ) -> dict:
        seed_rbac_defaults()

        plan = SubscriptionPlan.objects.get(pk=plan_id)
        tenant_code = generate_unique_tenant_code(company_data["company_name"])

        tenant = Tenant.objects.create(
            tenant_code=tenant_code,
            status=Tenant.Status.ACTIVE if activate_immediately else Tenant.Status.PENDING,
            employee_limit=employee_limit,
            **company_data,
        )

        # Create Head Office branch foundation
        Branch.unscoped_objects.create(
            tenant=tenant,
            name=f"{tenant.company_name} - Head Office",
            code="HQ-01",
            address=tenant.registered_address,
            city=tenant.city,
            state=tenant.state,
            country=tenant.country,
            is_head_office=True,
            is_active=True,
        )

        subscription = SubscriptionService.create_subscription(
            tenant=tenant,
            plan=plan,
            billing_cycle=billing_cycle,
            employee_count=employee_limit,
            start_as_trial=start_as_trial,
        )

        admin_email = admin_data["email"].strip().lower()
        admin_password = admin_data.get("password")
        admin_user = User.objects.filter(email__iexact=admin_email).first()
        if admin_user and admin_user.is_super_admin:
            raise ValidationError(
                "A SaaS Super Admin email cannot be used as a Company Admin. Please enter a separate customer email."
            )
        if not admin_user:
            admin_user = User.objects.create_user(
                email=admin_email,
                password=admin_password if admin_password else None,
                first_name=admin_data["first_name"],
                last_name=admin_data.get("last_name", ""),
                phone=admin_data.get("phone", ""),
                is_super_admin=False,
                is_active=True,
                email_verified=bool(admin_password),
                status=User.Status.ACTIVE if admin_password else User.Status.PENDING,
            )

        TenantMembership.objects.get_or_create(
            user=admin_user,
            tenant=tenant,
            defaults={"is_default": True, "is_active": True},
        )

        company_admin_role = Role.objects.get(tenant=None, code="COMPANY_ADMIN")
        UserRole.objects.get_or_create(
            tenant=tenant,
            user=admin_user,
            role=company_admin_role,
            defaults={"assigned_by": performed_by},
        )

        token_obj = AccountToken.objects.create(
            user=admin_user,
            token_type=AccountToken.TokenType.ACTIVATION,
            expires_at=timezone.now() + timedelta(hours=48),
        )
        NotificationService.send_account_activation(
            user=admin_user,
            token=str(token_obj.token),
            company_name=tenant.company_name,
            tenant_id=tenant.id,
        )

        AuditService.log(
            action="CUSTOMER_REGISTERED",
            module="Tenants",
            user=performed_by,
            tenant=tenant,
            request=request,
            record_reference=tenant.tenant_code,
            success=True,
            details={
                "tenant_code": tenant.tenant_code,
                "company_name": tenant.company_name,
                "plan_code": plan.plan_code,
                "employee_limit": employee_limit,
                "admin_email": admin_email,
            },
        )

        return {
            "tenant": tenant,
            "subscription": subscription,
            "admin_user": admin_user,
            "activation_token": str(token_obj.token),
        }
