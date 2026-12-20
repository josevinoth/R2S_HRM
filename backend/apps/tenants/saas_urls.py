from django.urls import include, path
from rest_framework.routers import DefaultRouter
from apps.tenants.saas_views import (
    SaasDashboardView,
    SaasPlatformSettingsView,
    SaasSystemHealthView,
    SaasTenantUserDetailView,
    SaasTenantViewSet,
    SaasUserDetailView,
    SaasUserListView,
)

router = DefaultRouter()
router.register("tenants", SaasTenantViewSet, basename="saas-tenants")

urlpatterns = [
    path("dashboard/", SaasDashboardView.as_view(), name="saas-dashboard"),
    path("users/", SaasUserListView.as_view(), name="saas-users"),
    path("users/<int:pk>/", SaasUserDetailView.as_view(), name="saas-user-detail"),
    path("tenants/<int:pk>/users/<int:user_id>/", SaasTenantUserDetailView.as_view(), name="saas-tenant-user-detail"),
    path("platform-settings/", SaasPlatformSettingsView.as_view(), name="saas-platform-settings"),
    path("system-health/", SaasSystemHealthView.as_view(), name="saas-system-health"),
    path("", include(router.urls)),
]
