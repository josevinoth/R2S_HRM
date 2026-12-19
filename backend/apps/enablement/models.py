from decimal import Decimal
from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import TenantScopedModel


class TrainingCourse(TenantScopedModel):
    CATEGORY_CHOICES = [
        ("Technical", "Technical"),
        ("Compliance", "Compliance"),
        ("Leadership", "Leadership"),
        ("Safety", "Safety"),
        ("Onboarding", "Onboarding"),
        ("Domain", "Domain"),
    ]
    DELIVERY_CHOICES = [
        ("Self-Paced", "Self-Paced"),
        ("Instructor-Led", "Instructor-Led"),
        ("Workshop", "Workshop"),
        ("Certification", "Certification"),
    ]

    code = models.CharField(max_length=32)
    title = models.CharField(max_length=200)
    category = models.CharField(max_length=40, choices=CATEGORY_CHOICES, default="Technical")
    delivery_mode = models.CharField(max_length=30, choices=DELIVERY_CHOICES, default="Self-Paced")
    instructor = models.CharField(max_length=150, blank=True, default="")
    duration_hours = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("2.00"))
    certification_name = models.CharField(max_length=150, blank=True, default="")
    is_mandatory = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    description = models.TextField(blank=True, default="")

    class Meta:
        db_table = "enb_training_courses"
        ordering = ["title"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "code"], name="uniq_enb_course_tenant_code"),
        ]

    def __str__(self):
        return f"{self.code} - {self.title}"


class EmployeeTraining(TenantScopedModel):
    STATUS_CHOICES = [
        ("Enrolled", "Enrolled"),
        ("In Progress", "In Progress"),
        ("Completed", "Completed"),
        ("Dropped", "Dropped"),
    ]

    course = models.ForeignKey(TrainingCourse, on_delete=models.CASCADE, related_name="enrollments")
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="training_enrollments")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Enrolled")
    progress_percent = models.PositiveSmallIntegerField(default=0)
    enrolled_at = models.DateField(default=timezone.localdate)
    due_date = models.DateField(null=True, blank=True)
    completed_at = models.DateField(null=True, blank=True)
    certificate_number = models.CharField(max_length=64, blank=True, default="")
    score_percent = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    notes = models.TextField(blank=True, default="")

    class Meta:
        db_table = "enb_employee_trainings"
        ordering = ["-enrolled_at", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "course", "employee"],
                name="uniq_enb_enrollment_tenant_course_emp",
            ),
        ]

    def __str__(self):
        return f"{self.employee.employee_code} -> {self.course.code} ({self.status})"


class HRLetterRequest(TenantScopedModel):
    LETTER_TYPE_CHOICES = [
        ("Bonafide", "Bonafide Certificate"),
        ("Address Proof", "Address Proof Letter"),
        ("Experience Letter", "Experience Letter"),
        ("Salary Certificate", "Salary Certificate"),
        ("Employment Verification", "Employment Verification Letter"),
    ]
    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Issued", "Issued"),
        ("Rejected", "Rejected"),
    ]

    request_number = models.CharField(max_length=40)
    employee = models.ForeignKey("employees.Employee", on_delete=models.CASCADE, related_name="letter_requests")
    letter_type = models.CharField(max_length=40, choices=LETTER_TYPE_CHOICES, default="Bonafide")
    addressed_to = models.CharField(max_length=200, blank=True, default="To Whomsoever It May Concern")
    purpose = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Pending")
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="reviewed_hr_letters",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    issued_date = models.DateField(null=True, blank=True)
    remarks = models.TextField(blank=True, default="")
    letter_content = models.TextField(blank=True, default="")

    class Meta:
        db_table = "enb_hr_letter_requests"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "request_number"],
                name="uniq_enb_letter_tenant_reqnum",
            ),
        ]

    def __str__(self):
        return f"{self.request_number} - {self.letter_type}"
