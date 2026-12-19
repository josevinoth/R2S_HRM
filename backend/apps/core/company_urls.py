from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.core.views import (
    AttendanceRecordViewSet,
    DocumentRecordViewSet,
    EmployeeRecordViewSet,
    SalaryRecordViewSet,
    StatutoryConfigurationViewSet,
)

router = DefaultRouter()
router.register("employees", EmployeeRecordViewSet, basename="company-employees")
router.register("salaries", SalaryRecordViewSet, basename="company-salaries")
router.register("attendance", AttendanceRecordViewSet, basename="company-attendance")
router.register("documents", DocumentRecordViewSet, basename="company-documents")
router.register("payroll-statutory", StatutoryConfigurationViewSet, basename="company-payroll-statutory")

urlpatterns = [
    path("", include(router.urls)),
]
