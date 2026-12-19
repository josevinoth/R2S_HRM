from django.urls import path
from rest_framework import generics, serializers
from apps.audit.models import AuditLog
from common.permissions import IsSuperAdmin, IsTenantUser


class AuditLogSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="user.email", read_only=True, default="System")
    tenant_code = serializers.CharField(source="tenant.tenant_code", read_only=True, default="Platform")

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "user_email",
            "tenant_code",
            "action",
            "module",
            "timestamp",
            "ip_address",
            "record_reference",
            "success",
            "details",
        ]


class SaasAuditLogListView(generics.ListAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [IsSuperAdmin]
    queryset = AuditLog.objects.select_related("user", "tenant").all()
    filterset_fields = ["module", "action", "success", "tenant"]
    search_fields = ["action", "module", "user__email", "record_reference"]


class CompanyAuditLogListView(generics.ListAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [IsTenantUser]
    filterset_fields = ["module", "action", "success"]
    search_fields = ["action", "module", "user__email", "record_reference"]

    def get_queryset(self):
        return AuditLog.objects.select_related("user", "tenant").filter(tenant=self.request.tenant)
