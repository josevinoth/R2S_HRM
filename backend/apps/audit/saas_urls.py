from django.urls import path
from apps.audit.views import SaasAuditLogListView

urlpatterns = [
    path("", SaasAuditLogListView.as_view(), name="saas-audit-logs"),
]
