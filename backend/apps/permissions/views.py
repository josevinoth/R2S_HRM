from django.db import transaction
from django.db.models import Q
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditService
from apps.permissions.models import Permission, Role, RolePermission
from common.permissions import HasTenantPermission, IsTenantUser


class PermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ["id", "code", "name", "module", "description"]


class RoleSerializer(serializers.ModelSerializer):
    permissions = serializers.SerializerMethodField()
    permission_codes = serializers.ListField(
        child=serializers.CharField(), write_only=True, required=False
    )

    class Meta:
        model = Role
        fields = [
            "id",
            "name",
            "code",
            "description",
            "is_system_role",
            "is_active",
            "permissions",
            "permission_codes",
        ]
        read_only_fields = ["id", "is_system_role"]

    def get_permissions(self, obj):
        return list(obj.role_permissions.select_related("permission").values_list("permission__code", flat=True))


class CompanyPermissionListView(APIView):
    permission_classes = [IsTenantUser]

    def get(self, request):
        perms = Permission.objects.all()
        return Response({"success": True, "results": PermissionSerializer(perms, many=True).data})


class CompanyRoleListCreateView(APIView):
    permission_classes = [HasTenantPermission]
    permission_map = {"GET": None, "POST": "manage_users"}

    def get(self, request):
        roles = Role.objects.filter(
            Q(tenant=request.tenant) | Q(tenant__isnull=True),
            is_active=True,
        ).order_by("-is_system_role", "name")
        return Response({"success": True, "results": RoleSerializer(roles, many=True).data})

    @transaction.atomic
    def post(self, request):
        serializer = RoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        perm_codes = serializer.validated_data.pop("permission_codes", [])
        role = Role.objects.create(
            tenant=request.tenant,
            is_system_role=False,
            **serializer.validated_data,
        )
        perms = Permission.objects.filter(code__in=perm_codes)
        for p in perms:
            RolePermission.objects.create(role=role, permission=p)

        AuditService.log(
            action="CUSTOM_ROLE_CREATED",
            module="RBAC",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=role.code,
            success=True,
            details={"role_name": role.name, "permissions": perm_codes},
        )
        return Response({"success": True, "data": RoleSerializer(role).data}, status=status.HTTP_201_CREATED)
