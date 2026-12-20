from django.urls import path
from apps.notifications.views import (
    CompanyNotificationListView,
    MarkAllNotificationsReadView,
    MarkNotificationReadView,
)

urlpatterns = [
    path("", CompanyNotificationListView.as_view(), name="company-notifications"),
    path("mark-all-read/", MarkAllNotificationsReadView.as_view(), name="company-notifications-mark-all"),
    path("<int:pk>/read/", MarkNotificationReadView.as_view(), name="company-notification-read"),
]
