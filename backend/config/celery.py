import os
from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

app = Celery("r2s_hrms")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
