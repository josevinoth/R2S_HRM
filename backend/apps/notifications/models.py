from django.db import models
from apps.core.models import TimeStampedModel


class Notification(TimeStampedModel):
    class Category(models.TextChoices):
        ACCOUNT = "Account", "Account"
        SUBSCRIPTION = "Subscription", "Subscription"
        SYSTEM = "System", "System"
        ALERT = "Alert", "Alert"

    tenant = models.ForeignKey(
        "tenants.Tenant", on_delete=models.CASCADE, null=True, blank=True, related_name="notifications"
    )
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=200)
    message = models.TextField()
    category = models.CharField(max_length=30, choices=Category.choices, default=Category.SYSTEM)
    is_read = models.BooleanField(default=False)

    class Meta:
        db_table = "notifications_in_app"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "is_read"]),
            models.Index(fields=["tenant", "user"]),
        ]


class EmailNotificationLog(TimeStampedModel):
    class Status(models.TextChoices):
        QUEUED = "Queued", "Queued"
        SENT = "Sent", "Sent"
        FAILED = "Failed", "Failed"

    tenant = models.ForeignKey(
        "tenants.Tenant", on_delete=models.SET_NULL, null=True, blank=True, related_name="email_logs"
    )
    recipient_email = models.EmailField(db_index=True)
    subject = models.CharField(max_length=255)
    template_name = models.CharField(max_length=100, default="generic")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.QUEUED)
    error_message = models.TextField(blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "notifications_email_logs"
        ordering = ["-created_at"]
