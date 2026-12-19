from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.enterprise.views import (
    AnnouncementViewSet,
    AssetViewSet,
    CompanyPolicyViewSet,
    ExitRequestViewSet,
)

router = DefaultRouter()
router.register("assets", AssetViewSet, basename="ent-assets")
router.register("exits", ExitRequestViewSet, basename="ent-exits")
router.register("announcements", AnnouncementViewSet, basename="ent-announcements")
router.register("policies", CompanyPolicyViewSet, basename="ent-policies")

urlpatterns = [
    path("", include(router.urls)),
]
