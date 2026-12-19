from datetime import timedelta
from decimal import Decimal
from django.db import connection
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import TenantMembership, User, UserSession
from apps.audit.models import AuditLog
from apps.audit.services import AuditService
from apps.core.models import EmployeeRecord
from apps.subscriptions.models import Invoice, Subscription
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
        return Response(
            {
                "success": True,
                "tenant": TenantSerializer(result["tenant"]).data,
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

    @action(detail=True, methods=["get"])
    def users(self, request, pk=None):
        tenant = self.get_object()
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
