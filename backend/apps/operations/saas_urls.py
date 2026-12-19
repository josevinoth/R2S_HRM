from django.urls import include, path
from rest_framework.routers import DefaultRouter
from apps.operations.views import SaasSupportTicketViewSet

router = DefaultRouter()
router.register("support", SaasSupportTicketViewSet, basename="saas-support")

urlpatterns = [
    path("", include(router.urls)),
]
