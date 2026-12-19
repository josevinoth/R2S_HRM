from django.urls import path
from apps.notifications.views import MarkNotificationReadView, SaasNotificationListView

urlpatterns = [
    path("", SaasNotificationListView.as_view(), name="saas-notifications"),
    path("<int:pk>/read/", MarkNotificationReadView.as_view(), name="saas-notification-read"),
]
