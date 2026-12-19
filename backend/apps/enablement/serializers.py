from rest_framework import serializers
from apps.enablement.models import EmployeeTraining, HRLetterRequest, TrainingCourse


class TrainingCourseSerializer(serializers.ModelSerializer):
    enrollment_count = serializers.SerializerMethodField()

    class Meta:
        model = TrainingCourse
        fields = [
            "id", "code", "title", "category", "delivery_mode", "instructor",
            "duration_hours", "certification_name", "is_mandatory", "is_active",
            "description", "enrollment_count", "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def get_enrollment_count(self, obj):
        return obj.enrollments.count()


class EmployeeTrainingSerializer(serializers.ModelSerializer):
    course_code = serializers.CharField(source="course.code", read_only=True)
    course_title = serializers.CharField(source="course.title", read_only=True)
    certification_name = serializers.CharField(source="course.certification_name", read_only=True)
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)

    class Meta:
        model = EmployeeTraining
        fields = [
            "id", "course", "course_code", "course_title", "certification_name",
            "employee", "employee_code", "employee_name",
            "status", "progress_percent", "enrolled_at", "due_date",
            "completed_at", "certificate_number", "score_percent", "notes", "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class HRLetterRequestSerializer(serializers.ModelSerializer):
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    reviewed_by_email = serializers.CharField(source="reviewed_by.email", read_only=True, default=None)

    class Meta:
        model = HRLetterRequest
        fields = [
            "id", "request_number", "employee", "employee_code", "employee_name",
            "letter_type", "addressed_to", "purpose", "status",
            "reviewed_by_email", "reviewed_at", "issued_date",
            "remarks", "letter_content", "created_at",
        ]
        read_only_fields = [
            "id", "request_number", "status", "reviewed_by_email",
            "reviewed_at", "issued_date", "letter_content", "created_at",
        ]
