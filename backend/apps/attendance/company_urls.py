from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.attendance.views import (
    AttendanceLogViewSet,
    AttendanceRegularizationViewSet,
    ESSAttendanceView,
    HolidayViewSet,
    ShiftAssignmentViewSet,
    ShiftRosterViewSet,
    ShiftViewSet,
    TimesheetViewSet,
)

router = DefaultRouter()
router.register("shifts", ShiftViewSet, basename="att-shifts")
router.register("shift-assignments", ShiftAssignmentViewSet, basename="att-shift-assignments")
router.register("holidays", HolidayViewSet, basename="att-holidays")
router.register("logs", AttendanceLogViewSet, basename="att-logs")
router.register("regularizations", AttendanceRegularizationViewSet, basename="att-regularizations")
router.register("timesheets", TimesheetViewSet, basename="att-timesheets")

urlpatterns = [
    path("ess/", ESSAttendanceView.as_view(), name="att-ess"),
    path("roster/", ShiftRosterViewSet.as_view({"get": "list", "post": "create"}), name="att-roster"),
    path("", include(router.urls)),
]
