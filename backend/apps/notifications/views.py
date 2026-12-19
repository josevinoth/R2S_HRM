from django.urls import path
from rest_framework import generics, permissions, serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.notifications.models import Notification
from common.permissions import IsSuperAdmin, IsTenantUser


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "title", "message", "category", "is_read", "created_at"]


class SaasNotificationListView(generics.ListAPIView):
    serializer_class = NotificationSerializer
    permission_classes = [IsSuperAdmin]

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)


class CompanyNotificationListView(generics.ListAPIView):
    serializer_class = NotificationSerializer
    permission_classes = [IsTenantUser]

    def get_queryset(self):
        return Notification.objects.filter(tenant=self.request.tenant, user=self.request.user)


class MarkNotificationReadView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        notif = Notification.objects.filter(pk=pk, user=request.user).first()
        if notif:
            notif.is_read = True
            notif.save(update_fields=["is_read", "updated_at"])
        return Response({"success": True})
