from datetime import timedelta
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import parsers, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import AccountToken, TenantMembership, User, UserSession
from apps.audit.models import AuditLog
from apps.audit.services import AuditService
from apps.core.models import EmployeeRecord
from apps.employees.models import Employee
from apps.notifications.services import NotificationService
from apps.permissions.models import Role, UserRole
from apps.subscriptions.models import Subscription
from apps.tenants.models import Branch
from apps.tenants.serializers import (
    BranchSerializer,
    CompanyUserCreateSerializer,
    CompanyUserUpdateSerializer,
    TenantSerializer,
)
from apps.tenants.services import remove_user_from_tenant, update_tenant_user_membership
from django.core.exceptions import ValidationError as DjangoValidationError
from common.permissions import HasTenantPermission, IsTenantUser
from common.referential_integrity import ProtectedDeleteMixin


class CompanyDashboardView(APIView):
    permission_classes = [IsTenantUser]

    def get(self, request):
        tenant = request.tenant
        active_users = TenantMembership.objects.filter(tenant=tenant, is_active=True).count()
        total_employees = EmployeeRecord.objects.filter(tenant=tenant).count()
        branches_count = Branch.objects.filter(tenant=tenant, is_active=True).count()
        sub = (
            Subscription.objects.select_related("subscription_plan")
            .filter(tenant=tenant)
            .order_by("-created_at")
            .first()
        )
        recent_logs = AuditLog.objects.select_related("user").filter(tenant=tenant)[:8]

        return Response(
            {
                "success": True,
                "data": {
                    "company_name": tenant.company_name,
                    "tenant_code": tenant.tenant_code,
                    "active_users": active_users,
                    "total_employees": total_employees,
                    "employee_limit": tenant.employee_limit,
                    "branches_count": branches_count,
                    "subscription": (
                        {
                            "plan_name": sub.subscription_plan.plan_name,
                            "status": sub.subscription_status,
                            "billing_cycle": sub.billing_cycle,
                            "end_date": sub.end_date,
                            "trial_end_date": sub.trial_end_date,
                            "enabled_modules": sub.resolved_enabled_modules,
                        }
                        if sub
                        else None
                    ),
                    "recent_activity": [
                        {
                            "id": log.id,
                            "action": log.action,
                            "module": log.module,
                            "user_email": log.user.email if log.user else "System",
                            "timestamp": log.timestamp,
                        }
                        for log in recent_logs
                    ],
                },
            }
        )


class CompanyProfileView(APIView):
    permission_classes = [HasTenantPermission]
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]
    permission_map = {"GET": None, "PATCH": "manage_company_settings"}

    def get(self, request):
        return Response({"success": True, "data": TenantSerializer(request.tenant, context={"request": request}).data})

    def patch(self, request):
        allowed_fields = {
            "company_name", "legal_company_name", "company_logo", "company_email",
            "company_phone", "registered_address", "country", "state", "city",
            "pincode", "timezone", "currency", "date_format", "financial_year_start",
        }
        filtered = {k: v for k, v in request.data.items() if k in allowed_fields}
        serializer = TenantSerializer(
            request.tenant, data=filtered, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        AuditService.log(
            action="COMPANY_PROFILE_UPDATED",
            module="CompanySettings",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=request.tenant.tenant_code,
            success=True,
        )
        return Response({"success": True, "data": serializer.data})


class CompanyBranchViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    serializer_class = BranchSerializer
    permission_classes = [HasTenantPermission]
    protected_relations = [
        ("employees", "employee(s)"),
        ("holidays", "holiday(s)"),
    ]
    permission_map = {
        "GET": None,
        "POST": "manage_company_settings",
        "PATCH": "manage_company_settings",
        "DELETE": "manage_company_settings",
    }

    def get_queryset(self):
        return Branch.objects.filter(tenant=self.request.tenant).order_by("-is_head_office", "name")

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)


class CompanyUserListCreateView(APIView):
    permission_classes = [HasTenantPermission]
    required_permission = "manage_users"

    def get(self, request):
        search = request.query_params.get("search", "").strip()
        memberships = TenantMembership.objects.select_related("user").filter(tenant=request.tenant)
        if search:
            memberships = memberships.filter(
                Q(user__email__icontains=search)
                | Q(user__first_name__icontains=search)
                | Q(user__last_name__icontains=search)
            )
        emp_by_user = {
            e.user_id: e
            for e in Employee.objects.filter(tenant=request.tenant, user_id__isnull=False)
        }
        results = [
            {
                "id": m.user.id,
                "email": m.user.email,
                "first_name": m.user.first_name,
                "last_name": m.user.last_name,
                "full_name": m.user.full_name,
                "phone": m.user.phone,
                "status": m.user.status,
                "is_active": m.is_active,
                "last_login": m.user.last_login,
                "employee_id": emp_by_user[m.user_id].id if m.user_id in emp_by_user else None,
                "employee_code": emp_by_user[m.user_id].employee_code if m.user_id in emp_by_user else None,
                "employment_status": emp_by_user[m.user_id].employment_status if m.user_id in emp_by_user else None,
                "roles": list(
                    m.user.user_roles.filter(tenant=request.tenant).values("role__id", "role__name", "role__code")
                ),
            }
            for m in memberships
        ]
        return Response({"success": True, "results": results})

    @transaction.atomic
    def post(self, request):
        serializer = CompanyUserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        linked_emp = None
        if d.get("employee_id"):
            linked_emp = Employee.objects.filter(tenant=request.tenant, pk=d["employee_id"]).first()
            if not linked_emp:
                return Response(
                    {"success": False, "error": {"message": "Selected employee was not found in this company."}},
                    status=status.HTTP_404_NOT_FOUND,
                )
            if linked_emp.employment_status in (
                Employee.EmploymentStatus.TERMINATED,
                Employee.EmploymentStatus.INACTIVE,
            ):
                return Response(
                    {
                        "success": False,
                        "error": {"message": "Cannot enable account access for a Terminated or Inactive employee."},
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        role = Role.objects.filter(
            Q(tenant=request.tenant) | Q(tenant__isnull=True),
            pk=d["role_id"],
            is_active=True,
        ).first()
        if not role:
            return Response(
                {"success": False, "error": {"message": "Invalid role for this company."}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        email = d["email"].strip().lower()
        user = User.objects.filter(email__iexact=email).first()
        if user and user.is_super_admin:
            return Response(
                {"success": False, "error": {"message": "Super Admin account cannot be modified from Company Users."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not user:
            pwd = d.get("password") or None
            user = User.objects.create_user(
                email=email,
                password=pwd,
                first_name=d["first_name"],
                last_name=d.get("last_name", ""),
                phone=d.get("phone", ""),
                is_super_admin=False,
                is_active=True,
                email_verified=bool(pwd),
                status=User.Status.ACTIVE if pwd else User.Status.PENDING,
            )
        elif d.get("password") and user.status == User.Status.PENDING:
            user.set_password(d["password"])
            user.status = User.Status.ACTIVE
            user.email_verified = True
            user.save(update_fields=["password", "status", "email_verified", "updated_at"])

        if linked_emp and not linked_emp.user_id:
            linked_emp.user = user
            linked_emp.save(update_fields=["user", "updated_at"])

        TenantMembership.objects.get_or_create(
            user=user,
            tenant=request.tenant,
            defaults={"is_default": True, "is_active": True},
        )
        UserRole.objects.get_or_create(
            tenant=request.tenant,
            user=user,
            role=role,
            defaults={"assigned_by": request.user},
        )

        activation_url = None
        if user.status == User.Status.PENDING:
            token_obj = AccountToken.objects.create(
                user=user,
                token_type=AccountToken.TokenType.ACTIVATION,
                expires_at=timezone.now() + timedelta(hours=48),
            )
            activation_url = f"/activate-account?token={token_obj.token}"
            NotificationService.send_account_activation(
                user=user,
                token=str(token_obj.token),
                company_name=request.tenant.company_name,
                tenant_id=request.tenant.id,
            )

        AuditService.log(
            action="COMPANY_USER_CREATED",
            module="Users",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=user.email,
            success=True,
            details={"email": user.email, "role": role.code},
        )
        return Response(
            {
                "success": True,
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "full_name": user.full_name,
                    "status": user.status,
                    "activation_url": activation_url,
                },
            },
            status=status.HTTP_201_CREATED,
        )


class CompanyUserDetailView(APIView):
    permission_classes = [HasTenantPermission]
    required_permission = "manage_users"

    def patch(self, request, pk):
        membership = TenantMembership.objects.select_related("user").filter(
            tenant=request.tenant, user_id=pk
        ).first()
        if not membership:
            return Response({"success": False, "error": {"message": "User not found in company."}}, status=404)

        serializer = CompanyUserUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user = update_tenant_user_membership(
                tenant=request.tenant,
                membership=membership,
                data=serializer.validated_data,
                performed_by=request.user,
                request=request,
                module="Users",
                action="COMPANY_USER_UPDATED",
            )
        except DjangoValidationError as exc:
            return Response(
                {"success": False, "error": {"message": exc.messages[0] if exc.messages else str(exc)}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"success": True, "message": "User updated successfully.", "status": user.status})

    def delete(self, request, pk):
        membership = TenantMembership.objects.select_related("user").filter(
            tenant=request.tenant, user_id=pk
        ).first()
        if not membership:
            return Response({"success": False, "error": {"message": "User not found in company."}}, status=404)

        try:
            res = remove_user_from_tenant(
                tenant=request.tenant,
                membership=membership,
                performed_by=request.user,
                request=request,
                module="Users",
                action="COMPANY_USER_REMOVED",
            )
        except DjangoValidationError as exc:
            return Response(
                {"success": False, "error": {"message": exc.messages[0] if exc.messages else str(exc)}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {
                "success": True,
                "message": f"Removed {res['email']} from {request.tenant.company_name}.",
                **res,
            }
        )
