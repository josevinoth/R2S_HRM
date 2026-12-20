from datetime import timedelta
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.accounts.models import AccountToken, TenantMembership, User, UserSession
from apps.audit.services import AuditService
from apps.employees.models import Employee
from apps.notifications.services import NotificationService
from apps.permissions.models import Role, UserRole
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import Subscription, SubscriptionPlan
from apps.subscriptions.services import SubscriptionService
from apps.tenants.models import Branch, Tenant
from common.tenant_context import platform_unscoped_context, tenant_context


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


@transaction.atomic
def update_tenant_user_membership(
    *,
    tenant: Tenant,
    membership: TenantMembership,
    data: dict,
    performed_by: User,
    request=None,
    module: str = "Users",
    action: str = "COMPANY_USER_UPDATED",
) -> User:
    """Update a tenant user's profile, login status, optional password, and tenant role."""
    user = membership.user

    if user.id == performed_by.id and data.get("status") in (User.Status.SUSPENDED, User.Status.INACTIVE):
        raise ValidationError("You cannot disable your own active admin account.")

    if user.is_super_admin and not performed_by.is_super_admin:
        raise ValidationError("Super Admin account properties cannot be modified from Company Users.")

    new_email = (data.get("email") or "").strip().lower()
    if new_email and new_email != user.email.lower():
        if User.objects.filter(email__iexact=new_email).exclude(pk=user.pk).exists():
            raise ValidationError("A user account with this email address already exists.")
        user.email = new_email

    for field in ("first_name", "last_name", "phone"):
        if field in data:
            setattr(user, field, data[field])

    new_status = data.get("status")
    if new_status:
        if user.is_super_admin and new_status in (User.Status.SUSPENDED, User.Status.INACTIVE):
            raise ValidationError("Cannot suspend a platform Super Admin from a tenant panel.")
        user.status = new_status
        if new_status in (User.Status.SUSPENDED, User.Status.INACTIVE):
            membership.is_active = False
            membership.save(update_fields=["is_active", "updated_at"])
            UserSession.objects.filter(tenant=tenant, user=user).update(is_revoked=True)
        elif new_status == User.Status.ACTIVE:
            membership.is_active = True
            user.is_active = True
            membership.save(update_fields=["is_active", "updated_at"])

    password = data.get("password") or ""
    if password:
        user.set_password(password)
        user.email_verified = True
        if user.status == User.Status.PENDING and not new_status:
            user.status = User.Status.ACTIVE
            membership.is_active = True
            user.is_active = True
            membership.save(update_fields=["is_active", "updated_at"])

    user.save()

    role_obj = None
    if data.get("role_id"):
        role_obj = Role.objects.filter(
            Q(tenant=tenant) | Q(tenant__isnull=True),
            pk=data["role_id"],
            is_active=True,
        ).first()
        if not role_obj:
            raise ValidationError("Invalid role for this company.")
    elif data.get("role_code"):
        role_obj = Role.objects.filter(
            Q(tenant=tenant) | Q(tenant__isnull=True),
            code=data["role_code"],
            is_active=True,
        ).first()
        if not role_obj:
            raise ValidationError("Invalid role code for this company.")

    if role_obj:
        UserRole.objects.filter(tenant=tenant, user=user).delete()
        UserRole.objects.create(tenant=tenant, user=user, role=role_obj, assigned_by=performed_by)

    AuditService.log(
        action=action,
        module=module,
        user=performed_by,
        tenant=tenant,
        request=request,
        record_reference=user.email,
        success=True,
        details={"status": user.status, "role": role_obj.code if role_obj else None},
    )
    return user


@transaction.atomic
def remove_user_from_tenant(
    *,
    tenant: Tenant,
    membership: TenantMembership,
    performed_by: User,
    request=None,
    module: str = "Users",
    action: str = "COMPANY_USER_REMOVED",
) -> dict:
    """
    Remove a user's access to `tenant`, unlink directory Employee without deleting
    Employee records, and delete the orphaned User account if no memberships remain.
    """
    user = membership.user
    if user.id == performed_by.id and not performed_by.is_super_admin:
        raise ValidationError("You cannot remove your own active admin account.")

    email = user.email
    is_super = user.is_super_admin
    UserSession.objects.filter(tenant=tenant, user=user).update(is_revoked=True)
    UserRole.objects.filter(tenant=tenant, user=user).delete()
    with tenant_context(tenant.id):
        Employee.objects.filter(tenant=tenant, user=user).update(user=None)
    membership.delete()

    user_deleted = False
    if not is_super and user.id != performed_by.id and not TenantMembership.objects.filter(user=user).exists():
        with platform_unscoped_context():
            user.delete()
            user_deleted = True

    AuditService.log(
        action=action,
        module=module,
        user=performed_by,
        tenant=tenant,
        request=request,
        record_reference=email,
        success=True,
        details={"email": email, "account_deleted": user_deleted},
    )
    return {"email": email, "account_deleted": user_deleted}
