from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.operations.views import (
    AppraisalCycleViewSet,
    CandidateApplicationViewSet,
    CandidateOfferViewSet,
    CompanySupportTicketViewSet,
    EmployeeGoalViewSet,
    ExpenseClaimViewSet,
    HRAnalyticsReportView,
    JobPostingViewSet,
    PerformanceReviewViewSet,
    RecruitmentRoleCompensationViewSet,
    WorkflowApprovalViewSet,
    WorkflowViewSet,
)

router = DefaultRouter()
router.register("jobs", JobPostingViewSet, basename="ops-jobs")
router.register("candidates", CandidateApplicationViewSet, basename="ops-candidates")
router.register("offers", CandidateOfferViewSet, basename="ops-offers")
router.register("role-compensations", RecruitmentRoleCompensationViewSet, basename="ops-role-compensations")
router.register("cycles", AppraisalCycleViewSet, basename="ops-cycles")
router.register("goals", EmployeeGoalViewSet, basename="ops-goals")
router.register("reviews", PerformanceReviewViewSet, basename="ops-reviews")
router.register("expenses", ExpenseClaimViewSet, basename="ops-expenses")
router.register("workflows", WorkflowViewSet, basename="ops-workflows")
router.register("workflow-approvals", WorkflowApprovalViewSet, basename="ops-workflow-approvals")
router.register("support", CompanySupportTicketViewSet, basename="ops-support")

urlpatterns = [
    path("reports/analytics/", HRAnalyticsReportView.as_view(), name="ops-analytics"),
    path("", include(router.urls)),
]
