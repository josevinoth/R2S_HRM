from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.payroll.views import (
    ESSPayslipView,
    EmployeeCompensationViewSet,
    EmployeeLoanViewSet,
    PayrollRunViewSet,
    PayrollStatutoryViewSet,
    RoleCompensationTemplateViewSet,
    TaxDeclarationViewSet,
)

router = DefaultRouter()
router.register("role-compensations", RoleCompensationTemplateViewSet, basename="pay-role-compensations")
router.register("compensations", EmployeeCompensationViewSet, basename="pay-compensations")
router.register("declarations", TaxDeclarationViewSet, basename="pay-declarations")
router.register("loans", EmployeeLoanViewSet, basename="pay-loans")
router.register("statutory", PayrollStatutoryViewSet, basename="pay-statutory")
router.register("runs", PayrollRunViewSet, basename="pay-runs")

urlpatterns = [
    path("ess/", ESSPayslipView.as_view(), name="pay-ess"),
    path("", include(router.urls)),
]
