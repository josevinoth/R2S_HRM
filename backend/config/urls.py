from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    # OpenAPI / Swagger
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    # API v1
    path("api/v1/public/", include("apps.operations.public_urls")),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/saas/", include("apps.tenants.saas_urls")),
    path("api/v1/saas/", include("apps.subscriptions.saas_urls")),
    path("api/v1/saas/audit-logs/", include("apps.audit.saas_urls")),
    path("api/v1/saas/notifications/", include("apps.notifications.saas_urls")),
    path("api/v1/saas/", include("apps.operations.saas_urls")),
    path("api/v1/company/", include("apps.tenants.company_urls")),
    path("api/v1/company/", include("apps.subscriptions.company_urls")),
    path("api/v1/company/", include("apps.permissions.company_urls")),
    path("api/v1/company/", include("apps.core.company_urls")),
    path("api/v1/company/hr/", include("apps.employees.company_urls")),
    path("api/v1/company/time/", include("apps.attendance.company_urls")),
    path("api/v1/company/leaves/", include("apps.leaves.company_urls")),
    path("api/v1/company/payroll/", include("apps.payroll.company_urls")),
    path("api/v1/company/analytics/", include("apps.analytics.urls")),
    path("api/v1/company/ops/", include("apps.operations.company_urls")),
    path("api/v1/company/enterprise/", include("apps.enterprise.company_urls")),
    path("api/v1/company/enablement/", include("apps.enablement.company_urls")),
    path("api/v1/company/audit-logs/", include("apps.audit.company_urls")),
    path("api/v1/company/notifications/", include("apps.notifications.company_urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
