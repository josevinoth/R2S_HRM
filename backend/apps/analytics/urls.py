from django.urls import path

from apps.analytics.views import (
    AnalyticsAttendanceView,
    AnalyticsExportView,
    AnalyticsLeaveView,
    AnalyticsMetaView,
    AnalyticsOverviewView,
    AnalyticsPayrollView,
    AnalyticsPerformanceView,
    AnalyticsRecruitmentView,
    AnalyticsWorkforceView,
)

urlpatterns = [
    path("meta/", AnalyticsMetaView.as_view(), name="analytics-meta"),
    path("overview/", AnalyticsOverviewView.as_view(), name="analytics-overview"),
    path("workforce/", AnalyticsWorkforceView.as_view(), name="analytics-workforce"),
    path("attendance/", AnalyticsAttendanceView.as_view(), name="analytics-attendance"),
    path("leave/", AnalyticsLeaveView.as_view(), name="analytics-leave"),
    path("payroll/", AnalyticsPayrollView.as_view(), name="analytics-payroll"),
    path("recruitment/", AnalyticsRecruitmentView.as_view(), name="analytics-recruitment"),
    path("performance/", AnalyticsPerformanceView.as_view(), name="analytics-performance"),
    path("export/", AnalyticsExportView.as_view(), name="analytics-export"),
]
