from django.urls import include, path
from rest_framework.routers import DefaultRouter
from apps.tenants.company_views import (
    CompanyBranchViewSet,
    CompanyDashboardView,
    CompanyProfileView,
    CompanyUserDetailView,
    CompanyUserListCreateView,
)

router = DefaultRouter()
router.register("branches", CompanyBranchViewSet, basename="company-branches")

urlpatterns = [
    path("dashboard/", CompanyDashboardView.as_view(), name="company-dashboard"),
    path("profile/", CompanyProfileView.as_view(), name="company-profile"),
    path("users/", CompanyUserListCreateView.as_view(), name="company-users"),
    path("users/<int:pk>/", CompanyUserDetailView.as_view(), name="company-user-detail"),
    path("", include(router.urls)),
]
