from django.urls import include, path
from rest_framework.routers import DefaultRouter
from apps.tenants.saas_views import (
    SaasDashboardView,
    SaasPlatformSettingsView,
    SaasSystemHealthView,
    SaasTenantViewSet,
    SaasUserListView,
)

router = DefaultRouter()
router.register("tenants", SaasTenantViewSet, basename="saas-tenants")

urlpatterns = [
    path("dashboard/", SaasDashboardView.as_view(), name="saas-dashboard"),
    path("users/", SaasUserListView.as_view(), name="saas-users"),
    path("platform-settings/", SaasPlatformSettingsView.as_view(), name="saas-platform-settings"),
    path("system-health/", SaasSystemHealthView.as_view(), name="saas-system-health"),
    path("", include(router.urls)),
]
