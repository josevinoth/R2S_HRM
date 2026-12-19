from django.urls import path
from apps.subscriptions.views import CompanySubscriptionView

urlpatterns = [
    path("subscription/", CompanySubscriptionView.as_view(), name="company-subscription"),
]
