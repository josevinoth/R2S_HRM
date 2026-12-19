from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.enablement.views import (
    EmployeeTrainingViewSet,
    HRLetterRequestViewSet,
    TrainingCourseViewSet,
)

router = DefaultRouter()
router.register("courses", TrainingCourseViewSet, basename="enb-courses")
router.register("enrollments", EmployeeTrainingViewSet, basename="enb-enrollments")
router.register("letters", HRLetterRequestViewSet, basename="enb-letters")

urlpatterns = [
    path("", include(router.urls)),
]
