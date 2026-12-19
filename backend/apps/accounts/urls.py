from django.urls import path
from apps.accounts.views import (
    ActivateAccountView,
    ChangePasswordView,
    CustomTokenRefreshView,
    ForgotPasswordView,
    LoginHistoryListView,
    LoginView,
    LogoutView,
    MeView,
    ResetPasswordView,
    RevokeSessionView,
    UserSessionListView,
)

urlpatterns = [
    path("login/", LoginView.as_view(), name="auth-login"),
    path("refresh/", CustomTokenRefreshView.as_view(), name="auth-refresh"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("forgot-password/", ForgotPasswordView.as_view(), name="auth-forgot-password"),
    path("reset-password/", ResetPasswordView.as_view(), name="auth-reset-password"),
    path("activate/", ActivateAccountView.as_view(), name="auth-activate"),
    path("change-password/", ChangePasswordView.as_view(), name="auth-change-password"),
    path("me/", MeView.as_view(), name="auth-me"),
    path("sessions/", UserSessionListView.as_view(), name="auth-sessions"),
    path("sessions/<int:pk>/revoke/", RevokeSessionView.as_view(), name="auth-session-revoke"),
    path("login-history/", LoginHistoryListView.as_view(), name="auth-login-history"),
]
