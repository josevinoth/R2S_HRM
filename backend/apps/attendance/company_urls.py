from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.attendance.views import (
    AttendanceLogViewSet,
    AttendanceRegularizationViewSet,
    ESSAttendanceView,
    HolidayViewSet,
    ShiftAssignmentViewSet,
    ShiftViewSet,
)

router = DefaultRouter()
router.register("shifts", ShiftViewSet, basename="att-shifts")
router.register("shift-assignments", ShiftAssignmentViewSet, basename="att-shift-assignments")
router.register("holidays", HolidayViewSet, basename="att-holidays")
router.register("logs", AttendanceLogViewSet, basename="att-logs")
router.register("regularizations", AttendanceRegularizationViewSet, basename="att-regularizations")

urlpatterns = [
    path("ess/", ESSAttendanceView.as_view(), name="att-ess"),
    path("", include(router.urls)),
]
