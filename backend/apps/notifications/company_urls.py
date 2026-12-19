from django.urls import path
from apps.notifications.views import CompanyNotificationListView, MarkNotificationReadView

urlpatterns = [
    path("", CompanyNotificationListView.as_view(), name="company-notifications"),
    path("<int:pk>/read/", MarkNotificationReadView.as_view(), name="company-notification-read"),
]
