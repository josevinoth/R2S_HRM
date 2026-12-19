from django.urls import include, path
from rest_framework.routers import DefaultRouter
from apps.subscriptions.views import SaasInvoiceViewSet, SaasPlanViewSet, SaasSubscriptionViewSet

router = DefaultRouter()
router.register("plans", SaasPlanViewSet, basename="saas-plans")
router.register("subscriptions", SaasSubscriptionViewSet, basename="saas-subscriptions")
router.register("invoices", SaasInvoiceViewSet, basename="saas-invoices")

urlpatterns = [
    path("", include(router.urls)),
]
