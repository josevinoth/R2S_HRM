from django.urls import path
from apps.permissions.views import CompanyPermissionListView, CompanyRoleListCreateView

urlpatterns = [
    path("roles/", CompanyRoleListCreateView.as_view(), name="company-roles"),
    path("permissions/", CompanyPermissionListView.as_view(), name="company-permissions"),
]
