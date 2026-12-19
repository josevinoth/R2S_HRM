from django.urls import path
from apps.audit.views import CompanyAuditLogListView

urlpatterns = [
    path("", CompanyAuditLogListView.as_view(), name="company-audit-logs"),
]
