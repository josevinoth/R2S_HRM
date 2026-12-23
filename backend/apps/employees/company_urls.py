from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.employees.views import (
    DepartmentViewSet,
    DesignationViewSet,
    ESSDocumentUploadView,
    ESSProfileView,
    ESSTeamView,
    EmployeeDocumentViewSet,
    EmployeeViewSet,
)

router = DefaultRouter()
router.register("departments", DepartmentViewSet, basename="hr-departments")
router.register("designations", DesignationViewSet, basename="hr-designations")
router.register("employees", EmployeeViewSet, basename="hr-employees")
router.register("documents", EmployeeDocumentViewSet, basename="hr-documents")

urlpatterns = [
    path("ess/me/", ESSProfileView.as_view(), name="hr-ess-me"),
    path("ess/documents/", ESSDocumentUploadView.as_view(), name="hr-ess-documents"),
    path("ess/team/", ESSTeamView.as_view(), name="hr-ess-team"),
    path("", include(router.urls)),
]
