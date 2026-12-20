from datetime import timedelta
from decimal import Decimal
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import connection, transaction
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone
from rest_framework import parsers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import TenantMembership, User, UserSession
from apps.audit.models import AuditLog
from apps.audit.services import AuditService
from apps.core.models import EmployeeRecord
from apps.subscriptions.models import Invoice, Subscription, SubscriptionPlan
from apps.subscriptions.services import SubscriptionService
from apps.tenants.models import PlatformConfiguration, Tenant
from apps.tenants.serializers import (
    CustomerRegistrationSerializer,
    PlatformConfigurationSerializer,
    TenantSerializer,
)
from apps.tenants.services import TenantRegistrationService
from common.permissions import IsSuperAdmin
from common.tenant_context import platform_unscoped_context


class SaasDashboardView(APIView):
    permission_classes = [IsSuperAdmin]

    def get(self, request):
        today = timezone.now().date()
        expiring_cutoff = today + timedelta(days=30)

        total_companies = Tenant.objects.count()
        active_companies = Tenant.objects.filter(status=Tenant.Status.ACTIVE).count()
        suspended_companies = Tenant.objects.filter(status=Tenant.Status.SUSPENDED).count()
        pending_companies = Tenant.objects.filter(status=Tenant.Status.PENDING).count()
        with platform_unscoped_context():
            total_employees = EmployeeRecord.unscoped_objects.count()

        active_subs = Subscription.objects.filter(
            subscription_status__in=[Subscription.Status.ACTIVE, Subscription.Status.TRIAL]
        )
        active_subscriptions_count = active_subs.count()
        expiring_subscriptions_count = active_subs.filter(
            end_date__gte=today, end_date__lte=expiring_cutoff
        ).count()

        mrr = (
            Subscription.objects.filter(subscription_status=Subscription.Status.ACTIVE).aggregate(
                total=Sum("monthly_amount")
            )["total"]
            or Decimal("0.00")
        )
        arr = (
            Subscription.objects.filter(subscription_status=Subscription.Status.ACTIVE).aggregate(
                total=Sum("annual_amount")
            )["total"]
            or Decimal("0.00")
        )
        subscription_revenue = (
            Invoice.objects.filter(status=Invoice.Status.PAID).aggregate(total=Sum("total_amount"))["total"]
            or Decimal("0.00")
        )

        growth_qs = (
            Tenant.objects.annotate(month=TruncMonth("created_at"))
            .values("month")
            .order_by("month")
        )
        growth_map = {}
        for row in growth_qs:
            m = row["month"].strftime("%Y-%m") if row["month"] else "Unknown"
            growth_map[m] = growth_map.get(m, 0) + 1
        customer_growth = [{"month": k, "count": v} for k, v in growth_map.items()]

        recent_logs = AuditLog.objects.select_related("user", "tenant").all()[:10]
        recent_activity = [
            {
                "id": log.id,
                "action": log.action,
                "module": log.module,
                "user_email": log.user.email if log.user else "System",
                "tenant_code": log.tenant.tenant_code if log.tenant else "Platform",
                "success": log.success,
                "timestamp": log.timestamp,
            }
            for log in recent_logs
        ]

        return Response(
            {
                "success": True,
                "data": {
                    "total_companies": total_companies,
                    "active_companies": active_companies,
                    "suspended_companies": suspended_companies,
                    "pending_companies": pending_companies,
                    "total_employees": total_employees,
                    "active_subscriptions": active_subscriptions_count,
                    "expiring_subscriptions": expiring_subscriptions_count,
                    "monthly_recurring_revenue": str(mrr),
                    "annual_recurring_revenue": str(arr),
                    "subscription_revenue": str(subscription_revenue),
                    "customer_growth": customer_growth,
                    "recent_activity": recent_activity,
                },
            }
        )


class SaasTenantViewSet(viewsets.ModelViewSet):
    serializer_class = TenantSerializer
    permission_classes = [IsSuperAdmin]
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]
    queryset = Tenant.objects.all().order_by("-created_at")
    search_fields = ["tenant_code", "company_name", "company_email", "city", "state"]
    filterset_fields = ["status", "country"]

    def create(self, request, *args, **kwargs):
        serializer = CustomerRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        company_data = {
            "company_name": d["company_name"],
            "legal_company_name": d.get("legal_company_name", ""),
            "company_logo": d.get("company_logo"),
            "company_email": d["company_email"],
            "company_phone": d.get("company_phone", ""),
            "registered_address": d.get("registered_address", ""),
            "country": d.get("country", "India"),
            "state": d.get("state", ""),
            "city": d.get("city", ""),
            "pincode": d.get("pincode", ""),
            "timezone": d.get("timezone", "Asia/Kolkata"),
            "currency": d.get("currency", "INR"),
            "date_format": d.get("date_format", "DD/MM/YYYY"),
            "financial_year_start": d.get("financial_year_start", "April"),
        }
        admin_data = {
            "first_name": d["admin_first_name"],
            "last_name": d.get("admin_last_name", ""),
            "email": d["admin_email"],
            "phone": d.get("admin_phone", ""),
            "password": d.get("admin_password", ""),
        }

        try:
            result = TenantRegistrationService.register_customer(
                company_data=company_data,
                admin_data=admin_data,
                plan_id=d["plan_id"],
                billing_cycle=d["billing_cycle"],
                employee_limit=d["employee_limit"],
                start_as_trial=d["start_as_trial"],
                activate_immediately=d["activate_immediately"],
                performed_by=request.user,
                request=request,
            )
        except DjangoValidationError as exc:
            return Response(
                {"success": False, "error": {"message": exc.messages[0] if exc.messages else str(exc)}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {
                "success": True,
                "tenant": TenantSerializer(result["tenant"], context={"request": request}).data,
                "admin_email": result["admin_user"].email,
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        tenant = self.get_object()
        tenant.status = Tenant.Status.ACTIVE
        tenant.save(update_fields=["status", "updated_at"])
        AuditService.log(
            action="CUSTOMER_ACTIVATED",
            module="Tenants",
            user=request.user,
            tenant=tenant,
            request=request,
            record_reference=tenant.tenant_code,
            success=True,
        )
        return Response({"success": True, "tenant": TenantSerializer(tenant).data})

    @action(detail=True, methods=["post"])
    def suspend(self, request, pk=None):
        tenant = self.get_object()
        tenant.status = Tenant.Status.SUSPENDED
        tenant.save(update_fields=["status", "updated_at"])
        AuditService.log(
            action="CUSTOMER_SUSPENDED",
            module="Tenants",
            user=request.user,
            tenant=tenant,
            request=request,
            record_reference=tenant.tenant_code,
            success=True,
        )
        return Response({"success": True, "tenant": TenantSerializer(tenant).data})

    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        tenant = self.get_object()
        tenant.status = Tenant.Status.INACTIVE
        tenant.save(update_fields=["status", "updated_at"])
        AuditService.log(
            action="CUSTOMER_DEACTIVATED",
            module="Tenants",
            user=request.user,
            tenant=tenant,
            request=request,
            record_reference=tenant.tenant_code,
            success=True,
        )
        return Response({"success": True, "tenant": TenantSerializer(tenant).data})

    @action(detail=True, methods=["post"], url_path="change-plan")
    def change_plan(self, request, pk=None):
        tenant = self.get_object()
        plan_id = request.data.get("subscription_plan_id")
        billing_cycle = request.data.get("billing_cycle", Subscription.BillingCycle.MONTHLY)
        employee_limit = request.data.get("employee_limit")

        plan = SubscriptionPlan.objects.filter(pk=plan_id, is_active=True).first()
        if not plan:
            return Response(
                {"success": False, "error": {"message": "Selected subscription plan was not found or is inactive."}},
                status=status.HTTP_404_NOT_FOUND,
            )
        if billing_cycle not in (Subscription.BillingCycle.MONTHLY, Subscription.BillingCycle.ANNUAL):
            return Response(
                {"success": False, "error": {"message": "billing_cycle must be Monthly or Annual."}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        sub = SubscriptionService.change_plan(
            tenant=tenant,
            plan=plan,
            billing_cycle=billing_cycle,
            employee_count=int(employee_limit) if employee_limit else None,
            start_as_trial=False,
        )
        AuditService.log(
            action="SUBSCRIPTION_PLAN_CHANGED",
            module="Subscriptions",
            user=request.user,
            tenant=tenant,
            request=request,
            record_reference=f"{tenant.tenant_code}:{plan.plan_code}",
            success=True,
            details={
                "plan_code": plan.plan_code,
                "billing_cycle": billing_cycle,
                "employee_limit": sub.billing_employee_count,
            },
        )
        tenant.refresh_from_db()
        return Response({"success": True, "tenant": TenantSerializer(tenant).data})

    @action(detail=True, methods=["get", "post"])
    def users(self, request, pk=None):
        tenant = self.get_object()
        if request.method == "POST":
            from apps.accounts.models import AccountToken
            from apps.notifications.services import NotificationService
            from apps.permissions.models import Role, UserRole
            from apps.permissions.services import seed_rbac_defaults

            email = (request.data.get("email") or "").strip().lower()
            first_name = (request.data.get("first_name") or "").strip()
            last_name = (request.data.get("last_name") or "").strip()
            password = request.data.get("password") or ""
            role_code = request.data.get("role_code") or "COMPANY_ADMIN"

            if not email or not first_name:
                return Response(
                    {"success": False, "error": {"message": "Email and first name are required."}},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            seed_rbac_defaults()
            with transaction.atomic():
                user = User.objects.filter(email__iexact=email).first()
                if user and user.is_super_admin:
                    return Response(
                        {"success": False, "error": {"message": "Super Admin email cannot be added as a company user."}},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                if not user:
                    user = User.objects.create_user(
                        email=email,
                        password=password if password else None,
                        first_name=first_name,
                        last_name=last_name,
                        is_super_admin=False,
                        is_active=True,
                        email_verified=bool(password),
                        status=User.Status.ACTIVE if password else User.Status.PENDING,
                    )
                TenantMembership.objects.get_or_create(
                    user=user, tenant=tenant, defaults={"is_default": True, "is_active": True}
                )
                role = Role.objects.filter(tenant=None, code=role_code).first()
                if role:
                    UserRole.objects.get_or_create(
                        tenant=tenant, user=user, role=role, defaults={"assigned_by": request.user}
                    )
                if user.status == User.Status.PENDING:
                    tok = AccountToken.objects.create(
                        user=user,
                        token_type=AccountToken.TokenType.ACTIVATION,
                        expires_at=timezone.now() + timedelta(hours=48),
                    )
                    NotificationService.send_account_activation(
                        user=user, token=str(tok.token), company_name=tenant.company_name, tenant_id=tenant.id
                    )
            AuditService.log(
                action="COMPANY_ADMIN_ADDED",
                module="Tenants",
                user=request.user,
                tenant=tenant,
                request=request,
                record_reference=user.email,
                success=True,
            )
            return Response({"success": True, "email": user.email, "status": user.status}, status=201)

        memberships = TenantMembership.objects.select_related("user").filter(tenant=tenant)
        data = [
            {
                "id": m.user.id,
                "email": m.user.email,
                "full_name": m.user.full_name,
                "status": m.user.status,
                "is_active": m.is_active,
                "last_login": m.user.last_login,
                "roles": list(
                    m.user.user_roles.filter(tenant=tenant).values_list("role__name", flat=True)
                ),
            }
            for m in memberships
        ]
        return Response({"success": True, "results": data})

    @action(detail=True, methods=["get"])
    def activity(self, request, pk=None):
        tenant = self.get_object()
        logs = AuditLog.objects.select_related("user").filter(tenant=tenant)[:50]
        data = [
            {
                "id": log.id,
                "action": log.action,
                "module": log.module,
                "user_email": log.user.email if log.user else "System",
                "success": log.success,
                "ip_address": log.ip_address,
                "timestamp": log.timestamp,
                "details": log.details,
            }
            for log in logs
        ]
        return Response({"success": True, "results": data})


class SaasUserListView(APIView):
    permission_classes = [IsSuperAdmin]

    def get(self, request):
        search = request.query_params.get("search", "").strip()
        qs = User.objects.all().order_by("-created_at")
        if search:
            qs = qs.filter(email__icontains=search)
        results = [
            {
                "id": u.id,
                "email": u.email,
                "full_name": u.full_name,
                "is_super_admin": u.is_super_admin,
                "status": u.status,
                "last_login": u.last_login,
                "tenants": list(
                    u.tenant_memberships.select_related("tenant").values(
                        "tenant__id", "tenant__tenant_code", "tenant__company_name"
                    )
                ),
            }
            for u in qs[:100]
        ]
        return Response({"success": True, "results": results})


class SaasPlatformSettingsView(APIView):
    permission_classes = [IsSuperAdmin]

    def get(self, request):
        cfg, _ = PlatformConfiguration.objects.get_or_create(pk=1)
        return Response({"success": True, "data": PlatformConfigurationSerializer(cfg).data})

    def patch(self, request):
        cfg, _ = PlatformConfiguration.objects.get_or_create(pk=1)
        serializer = PlatformConfigurationSerializer(cfg, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        AuditService.log(
            action="PLATFORM_CONFIG_UPDATED",
            module="PlatformSettings",
            user=request.user,
            request=request,
            record_reference=str(cfg.id),
            success=True,
        )
        return Response({"success": True, "data": serializer.data})


class SaasSystemHealthView(APIView):
    permission_classes = [IsSuperAdmin]

    def get(self, request):
        db_ok = False
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1;")
                db_ok = True
        except Exception:
            db_ok = False

        return Response(
            {
                "success": True,
                "data": {
                    "database_connected": db_ok,
                    "database_vendor": connection.vendor,
                    "active_sessions": UserSession.objects.filter(is_revoked=False).count(),
                    "total_tenants": Tenant.objects.count(),
                    "total_users": User.objects.count(),
                    "server_time": timezone.now(),
                },
            }
        )
