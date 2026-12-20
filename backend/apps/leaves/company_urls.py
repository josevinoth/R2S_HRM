from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.leaves.views import (
    CompOffRequestViewSet,
    ESSLeaveView,
    LeaveBalanceViewSet,
    LeaveRequestViewSet,
    LeaveTypeViewSet,
)

router = DefaultRouter()
router.register("types", LeaveTypeViewSet, basename="lv-types")
router.register("balances", LeaveBalanceViewSet, basename="lv-balances")
router.register("requests", LeaveRequestViewSet, basename="lv-requests")
router.register("comp-offs", CompOffRequestViewSet, basename="lv-compoffs")

urlpatterns = [
    path("ess/", ESSLeaveView.as_view(), name="lv-ess"),
    path("", include(router.urls)),
]
