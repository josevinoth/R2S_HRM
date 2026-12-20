from django.urls import path
from apps.notifications.views import (
    MarkAllNotificationsReadView,
    MarkNotificationReadView,
    SaasNotificationListView,
)

urlpatterns = [
    path("", SaasNotificationListView.as_view(), name="saas-notifications"),
    path("mark-all-read/", MarkAllNotificationsReadView.as_view(), name="saas-notifications-mark-all"),
    path("<int:pk>/read/", MarkNotificationReadView.as_view(), name="saas-notification-read"),
]
