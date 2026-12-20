from datetime import timedelta
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.accounts.models import (
    AccountToken,
    LoginHistory,
    TenantMembership,
    User,
    UserSession,
)
from apps.accounts.serializers import (
    ActivateAccountSerializer,
    ChangePasswordSerializer,
    ForgotPasswordSerializer,
    LoginHistorySerializer,
    LoginSerializer,
    LogoutSerializer,
    ResetPasswordSerializer,
    TrialRegistrationSerializer,
    UserProfileSerializer,
    UserSessionSerializer,
)
from apps.audit.services import AuditService, get_client_ip
from apps.notifications.services import NotificationService
from apps.permissions.services import get_user_permissions
from apps.subscriptions.models import Subscription
from apps.subscriptions.services import SubscriptionService
from apps.tenants.models import PlatformConfiguration
from apps.tenants.services import DEMO_MODULE_CATALOG, TenantRegistrationService


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"
    serializer_class = LoginSerializer

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        password = serializer.validated_data["password"]
        ip = get_client_ip(request)
        ua = request.META.get("HTTP_USER_AGENT", "")[:512]

        user = User.objects.filter(email__iexact=email).first()
        if not user:
            LoginHistory.objects.create(
                email=email, ip_address=ip, user_agent=ua, success=False, failure_reason="Invalid credentials"
            )
            AuditService.log(
                action="LOGIN_FAILED", module="Auth", request=request, success=False,
                details={"email": email, "reason": "Unknown email"},
            )
            return Response(
                {"success": False, "error": {"message": "Invalid email or password."}},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if user.is_locked():
            LoginHistory.objects.create(
                user=user, email=email, ip_address=ip, user_agent=ua,
                success=False, failure_reason="Account temporarily locked",
            )
            return Response(
                {"success": False, "error": {"message": "Account is temporarily locked due to failed login attempts."}},
                status=status.HTTP_403_FORBIDDEN,
            )

        if not user.check_password(password):
            config = PlatformConfiguration.objects.first()
            max_attempts = config.max_failed_login_attempts if config else 5
            lockout_mins = config.lockout_minutes if config else 15

            user.failed_login_attempts += 1
            if user.failed_login_attempts >= max_attempts:
                user.locked_until = timezone.now() + timedelta(minutes=lockout_mins)
            user.save(update_fields=["failed_login_attempts", "locked_until", "updated_at"])

            LoginHistory.objects.create(
                user=user, email=email, ip_address=ip, user_agent=ua,
                success=False, failure_reason="Invalid password",
            )
            AuditService.log(
                action="LOGIN_FAILED", module="Auth", user=user, request=request,
                success=False, details={"email": email, "attempts": user.failed_login_attempts},
            )
            return Response(
                {"success": False, "error": {"message": "Invalid email or password."}},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_active or user.status != User.Status.ACTIVE:
            LoginHistory.objects.create(
                user=user, email=email, ip_address=ip, user_agent=ua,
                success=False, failure_reason=f"User status is {user.status}",
            )
            return Response(
                {"success": False, "error": {"message": f"Account is {user.status}. Please contact administrator."}},
                status=status.HTTP_403_FORBIDDEN,
            )

        active_tenant = None
        memberships = []
        if not user.is_super_admin:
            memberships = list(
                TenantMembership.objects.select_related("tenant").filter(user=user, is_active=True)
            )
            if not memberships:
                return Response(
                    {"success": False, "error": {"message": "No active company membership found."}},
                    status=status.HTTP_403_FORBIDDEN,
                )
            default_m = next((m for m in memberships if m.is_default), memberships[0])
            if default_m.tenant.status != "Active":
                return Response(
                    {"success": False, "error": {"message": f"Company account is {default_m.tenant.status}."}},
                    status=status.HTTP_403_FORBIDDEN,
                )
            active_tenant = default_m.tenant
            if Subscription.objects.filter(tenant=active_tenant).exists() and not SubscriptionService.has_active_access(active_tenant):
                LoginHistory.objects.create(
                    user=user,
                    email=email,
                    tenant=active_tenant,
                    ip_address=ip,
                    user_agent=ua,
                    success=False,
                    failure_reason="Trial or subscription expired",
                )
                return Response(
                    {
                        "success": False,
                        "error": {
                            "message": "Your 14-day free trial or subscription has expired. Access is denied. Please contact R2S support or upgrade your subscription."
                        },
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

        # Reset failed login attempts
        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login = timezone.now()
        user.last_login_ip = ip
        user.save(update_fields=["failed_login_attempts", "locked_until", "last_login", "last_login_ip", "updated_at"])

        refresh = RefreshToken.for_user(user)
        refresh["is_super_admin"] = user.is_super_admin
        if active_tenant:
            refresh["tenant_id"] = active_tenant.id

        UserSession.objects.create(
            user=user,
            tenant=active_tenant,
            jti=str(refresh["jti"]),
            ip_address=ip,
            user_agent=ua,
            expires_at=timezone.now() + timedelta(days=1),
        )
        LoginHistory.objects.create(
            user=user, email=email, tenant=active_tenant, ip_address=ip, user_agent=ua, success=True
        )
        AuditService.log(
            action="LOGIN_SUCCESS",
            module="Auth",
            user=user,
            tenant=active_tenant,
            request=request,
            record_reference=str(user.id),
            success=True,
        )

        perms = get_user_permissions(user, active_tenant) if active_tenant else []
        active_sub = SubscriptionService.get_active_subscription(active_tenant) if active_tenant else None
        enabled_modules = active_sub.resolved_enabled_modules if active_sub else []
        roles = []
        if active_tenant:
            roles = list(
                user.user_roles.filter(tenant=active_tenant).values_list("role__code", flat=True)
            )

        return Response(
            {
                "success": True,
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserProfileSerializer(user).data,
                "tenant": (
                    {
                        "id": active_tenant.id,
                        "tenant_code": active_tenant.tenant_code,
                        "company_name": active_tenant.company_name,
                        "currency": active_tenant.currency,
                        "timezone": active_tenant.timezone,
                        "status": active_tenant.status,
                        "subscription_status": active_sub.subscription_status if active_sub else None,
                        "trial_end_date": active_sub.trial_end_date if active_sub else None,
                        "is_trial": bool(active_sub and active_sub.subscription_status == Subscription.Status.TRIAL),
                    }
                    if active_tenant
                    else None
                ),
                "roles": roles,
                "permissions": perms,
                "enabled_modules": enabled_modules,
            },
            status=status.HTTP_200_OK,
        )


class CustomTokenRefreshView(TokenRefreshView):
    permission_classes = [permissions.AllowAny]


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = LogoutSerializer

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = RefreshToken(serializer.validated_data["refresh"])
            jti = str(token.get("jti", ""))
            token.blacklist()
            if jti:
                UserSession.objects.filter(user=request.user, jti=jti).update(is_revoked=True)
        except TokenError:
            return Response(
                {"success": False, "error": {"message": "Invalid or expired refresh token."}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        AuditService.log(
            action="LOGOUT",
            module="Auth",
            user=request.user,
            tenant=getattr(request, "tenant", None),
            request=request,
            success=True,
        )
        return Response({"success": True, "message": "Logged out successfully."})


class ForgotPasswordView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"
    serializer_class = ForgotPasswordSerializer

    def post(self, request):
        from django.conf import settings

        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        dev_reset_url = None
        if user:
            token_obj = AccountToken.objects.create(
                user=user,
                token_type=AccountToken.TokenType.PASSWORD_RESET,
                expires_at=timezone.now() + timedelta(hours=2),
            )
            membership = user.tenant_memberships.filter(is_active=True).first()
            NotificationService.send_password_reset(
                user=user,
                token=str(token_obj.token),
                tenant_id=membership.tenant_id if membership else None,
            )
            if settings.DEBUG and "console" in str(settings.EMAIL_BACKEND).lower():
                dev_reset_url = f"/reset-password?token={token_obj.token}"
            AuditService.log(
                action="PASSWORD_RESET_REQUESTED",
                module="Auth",
                user=user,
                tenant=membership.tenant if membership else None,
                request=request,
                success=True,
            )
        payload = {
            "success": True,
            "message": "If an account exists with this email, a reset link has been sent.",
        }
        if dev_reset_url:
            payload["dev_reset_url"] = dev_reset_url
        return Response(payload)


class ResetPasswordView(APIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = ResetPasswordSerializer

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_obj = AccountToken.objects.select_related("user").filter(
            token=serializer.validated_data["token"],
            token_type=AccountToken.TokenType.PASSWORD_RESET,
        ).first()
        if not token_obj or not token_obj.is_valid():
            return Response(
                {"success": False, "error": {"message": "Invalid or expired password reset token."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = token_obj.user
        if user.status == User.Status.SUSPENDED:
            return Response(
                {"success": False, "error": {"message": "Account is suspended. Contact your administrator."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        user.set_password(serializer.validated_data["new_password"])
        user.failed_login_attempts = 0
        user.locked_until = None
        if user.status == User.Status.PENDING:
            user.status = User.Status.ACTIVE
            user.email_verified = True
        user.save(
            update_fields=[
                "password",
                "failed_login_attempts",
                "locked_until",
                "status",
                "email_verified",
                "updated_at",
            ]
        )
        token_obj.used_at = timezone.now()
        token_obj.save(update_fields=["used_at"])
        AuditService.log(
            action="PASSWORD_RESET_COMPLETED", module="Auth", user=user, request=request, success=True
        )
        return Response({"success": True, "message": "Password reset successfully. You can now sign in."})


class ActivateAccountView(APIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = ActivateAccountSerializer

    def post(self, request):
        serializer = ActivateAccountSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_obj = AccountToken.objects.select_related("user").filter(
            token=serializer.validated_data["token"],
            token_type=AccountToken.TokenType.ACTIVATION,
        ).first()
        if not token_obj or not token_obj.is_valid():
            return Response(
                {"success": False, "error": {"message": "Invalid or expired activation token."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = token_obj.user
        user.set_password(serializer.validated_data["password"])
        user.email_verified = True
        user.is_active = True
        user.status = User.Status.ACTIVE
        user.save(update_fields=["password", "email_verified", "is_active", "status", "updated_at"])
        token_obj.used_at = timezone.now()
        token_obj.save(update_fields=["used_at"])
        AuditService.log(
            action="ACCOUNT_ACTIVATED", module="Auth", user=user, request=request, success=True
        )
        return Response({"success": True, "message": "Account activated successfully. You can now sign in."})


class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ChangePasswordSerializer

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not request.user.check_password(serializer.validated_data["old_password"]):
            return Response(
                {"success": False, "error": {"message": "Current password is incorrect."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password", "updated_at"])
        AuditService.log(
            action="PASSWORD_CHANGED",
            module="Auth",
            user=request.user,
            tenant=getattr(request, "tenant", None),
            request=request,
            success=True,
        )
        return Response({"success": True, "message": "Password changed successfully."})


class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        tenant = getattr(request, "tenant", None)
        if tenant and Subscription.objects.filter(tenant=tenant).exists() and not SubscriptionService.has_active_access(tenant):
            return Response(
                {
                    "success": False,
                    "error": {"message": "Your 14-day free trial or subscription has expired. Access is denied."},
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        perms = get_user_permissions(request.user, tenant) if tenant else []
        active_sub = SubscriptionService.get_active_subscription(tenant) if tenant else None
        enabled_modules = active_sub.resolved_enabled_modules if active_sub else []
        roles = (
            list(request.user.user_roles.filter(tenant=tenant).values_list("role__code", flat=True))
            if tenant
            else []
        )
        return Response(
            {
                "success": True,
                "user": UserProfileSerializer(request.user).data,
                "tenant": (
                    {
                        "id": tenant.id,
                        "tenant_code": tenant.tenant_code,
                        "company_name": tenant.company_name,
                        "currency": tenant.currency,
                        "timezone": tenant.timezone,
                        "status": tenant.status,
                        "subscription_status": active_sub.subscription_status if active_sub else None,
                        "trial_end_date": active_sub.trial_end_date if active_sub else None,
                        "is_trial": bool(active_sub and active_sub.subscription_status == Subscription.Status.TRIAL),
                    }
                    if tenant
                    else None
                ),
                "roles": roles,
                "permissions": perms,
                "enabled_modules": enabled_modules,
            }
        )


class TrialOptionsView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response(
            {
                "success": True,
                "trial_days": 14,
                "modules": DEMO_MODULE_CATALOG,
                "default_selected": ["CORE_HR", "ATTENDANCE", "LEAVE"],
            }
        )


class TrialRegisterView(APIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = TrialRegistrationSerializer

    def post(self, request):
        serializer = TrialRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        try:
            res = TenantRegistrationService.register_trial_company(
                company_name=d["company_name"],
                first_name=d["first_name"],
                last_name=d.get("last_name", ""),
                email=d["email"],
                phone=d["phone"],
                employee_count=d["employee_count"],
                password=d["password"],
                selected_modules=d.get("selected_modules", []),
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
                "message": "14-day free trial created! A welcome email with your login link has been sent.",
                "tenant_code": res["tenant"].tenant_code,
                "company_name": res["tenant"].company_name,
                "email": res["admin_user"].email,
                "trial_end_date": res["trial_end_date"],
                "enabled_modules": res["enabled_modules"],
                "login_url": res["login_url"],
            },
            status=status.HTTP_201_CREATED,
        )


class UserSessionListView(generics.ListAPIView):
    serializer_class = UserSessionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return UserSession.objects.filter(user=self.request.user)


class RevokeSessionView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        session = UserSession.objects.filter(pk=pk, user=request.user).first()
        if not session:
            return Response({"success": False, "error": {"message": "Session not found."}}, status=404)
        session.is_revoked = True
        session.save(update_fields=["is_revoked"])
        return Response({"success": True, "message": "Session revoked."})


class LoginHistoryListView(generics.ListAPIView):
    serializer_class = LoginHistorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return LoginHistory.objects.filter(user=self.request.user)
