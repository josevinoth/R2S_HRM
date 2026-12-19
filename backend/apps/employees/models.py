from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import TenantScopedModel


class Department(TenantScopedModel):
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=30)
    parent_department = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="sub_departments"
    )
    head_of_department = models.ForeignKey(
        "employees.Employee",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="headed_departments",
    )
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "hr2_departments"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "code"], name="uq_hr2_dept_tenant_code"),
            models.UniqueConstraint(fields=["tenant", "name"], name="uq_hr2_dept_tenant_name"),
        ]

    def __str__(self):
        return f"{self.name} ({self.code})"


class Designation(TenantScopedModel):
    title = models.CharField(max_length=120)
    code = models.CharField(max_length=30)
    level = models.CharField(max_length=40, blank=True, help_text="Grade or Band e.g. L3, M1")
    department = models.ForeignKey(
        Department, on_delete=models.SET_NULL, null=True, blank=True, related_name="designations"
    )
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "hr2_designations"
        ordering = ["title"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "code"], name="uq_hr2_desig_tenant_code"),
        ]

    def __str__(self):
        return f"{self.title} ({self.code})"


class Employee(TenantScopedModel):
    class EmploymentType(models.TextChoices):
        FULL_TIME = "Full-Time", "Full-Time"
        PART_TIME = "Part-Time", "Part-Time"
        CONTRACT = "Contract", "Contract"
        INTERN = "Intern", "Intern"
        CONSULTANT = "Consultant", "Consultant"

    class EmploymentStatus(models.TextChoices):
        DRAFT = "Draft", "Draft"
        ONBOARDING = "Onboarding", "Onboarding"
        PROBATION = "Probation", "Probation"
        ACTIVE = "Active", "Active"
        NOTICE_PERIOD = "Notice Period", "Notice Period"
        INACTIVE = "Inactive", "Inactive"
        TERMINATED = "Terminated", "Terminated"

    class Gender(models.TextChoices):
        MALE = "Male", "Male"
        FEMALE = "Female", "Female"
        OTHER = "Other", "Other"
        PREFER_NOT_TO_SAY = "Prefer not to say", "Prefer not to say"

    user = models.OneToOneField(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employee_profile",
    )
    employee_code = models.CharField(max_length=50)
    first_name = models.CharField(max_length=100)
    middle_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100)
    email = models.EmailField()
    personal_email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=25, choices=Gender.choices, blank=True)
    marital_status = models.CharField(max_length=30, blank=True)
    blood_group = models.CharField(max_length=10, blank=True)

    # Organization & Hierarchy
    branch = models.ForeignKey(
        "tenants.Branch", on_delete=models.SET_NULL, null=True, blank=True, related_name="employees"
    )
    department = models.ForeignKey(
        Department, on_delete=models.SET_NULL, null=True, blank=True, related_name="employees"
    )
    designation = models.ForeignKey(
        Designation, on_delete=models.SET_NULL, null=True, blank=True, related_name="employees"
    )
    reporting_manager = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="direct_reports"
    )

    # Lifecycle
    employment_type = models.CharField(
        max_length=20, choices=EmploymentType.choices, default=EmploymentType.FULL_TIME
    )
    biometric_enabled = models.BooleanField(
        default=False,
        help_text="When False, employee enters working hours via Timesheets instead of biometric devices.",
    )
    employment_status = models.CharField(
        max_length=20, choices=EmploymentStatus.choices, default=EmploymentStatus.ONBOARDING, db_index=True
    )
    date_of_joining = models.DateField(null=True, blank=True)
    probation_end_date = models.DateField(null=True, blank=True)
    confirmation_date = models.DateField(null=True, blank=True)
    exit_date = models.DateField(null=True, blank=True)
    exit_reason = models.TextField(blank=True)

    # Address & Emergency
    current_address = models.TextField(blank=True)
    permanent_address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    pincode = models.CharField(max_length=20, blank=True)
    emergency_contact_name = models.CharField(max_length=120, blank=True)
    emergency_contact_phone = models.CharField(max_length=30, blank=True)
    emergency_contact_relation = models.CharField(max_length=60, blank=True)

    # Statutory & Bank (masked in standard directory responses)
    pan_number = models.CharField(max_length=20, blank=True)
    uan_number = models.CharField(max_length=30, blank=True)
    esic_number = models.CharField(max_length=30, blank=True)
    bank_name = models.CharField(max_length=120, blank=True)
    bank_account_number = models.CharField(max_length=40, blank=True)
    ifsc_code = models.CharField(max_length=20, blank=True)

    class Meta:
        db_table = "hr2_employees"
        ordering = ["employee_code"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "employee_code"], name="uq_hr2_emp_tenant_code"),
            models.UniqueConstraint(fields=["tenant", "email"], name="uq_hr2_emp_tenant_email"),
        ]
        indexes = [
            models.Index(fields=["tenant", "employment_status"]),
            models.Index(fields=["tenant", "department"]),
            models.Index(fields=["tenant", "reporting_manager"]),
        ]

    @property
    def full_name(self):
        parts = [self.first_name, self.middle_name, self.last_name]
        return " ".join(p for p in parts if p).strip()

    def clean(self):
        if self.reporting_manager_id and self.reporting_manager_id == self.id:
            raise ValidationError("An employee cannot be their own reporting manager.")
        if self.reporting_manager_id and self.tenant_id and self.reporting_manager.tenant_id != self.tenant_id:
            raise ValidationError("Reporting manager must belong to the same tenant.")
        if self.department_id and self.tenant_id and self.department.tenant_id != self.tenant_id:
            raise ValidationError("Department must belong to the same tenant.")
        if self.designation_id and self.tenant_id and self.designation.tenant_id != self.tenant_id:
            raise ValidationError("Designation must belong to the same tenant.")

    def __str__(self):
        return f"{self.employee_code} - {self.full_name}"


class EmployeeOnboardingTask(TenantScopedModel):
    class Category(models.TextChoices):
        HR = "HR", "HR & Documentation"
        IT = "IT", "IT & Assets"
        COMPLIANCE = "Compliance", "Compliance & Statutory"
        FACILITIES = "Facilities", "Facilities & Access"

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="onboarding_tasks")
    title = models.CharField(max_length=200)
    category = models.CharField(max_length=30, choices=Category.choices, default=Category.HR)
    assigned_to = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_onboarding_tasks"
    )
    due_date = models.DateField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "hr2_onboarding_tasks"
        ordering = ["is_completed", "due_date", "id"]


class EmployeeDocument(TenantScopedModel):
    class Category(models.TextChoices):
        IDENTITY = "Identity", "Identity Proof"
        OFFER_LETTER = "Offer Letter", "Offer / Appointment Letter"
        EDUCATION = "Education", "Education Certificates"
        EXPERIENCE = "Experience", "Experience / Relieving"
        TAX = "Tax", "Tax & Statutory"
        POLICY = "Policy", "Signed Policy"
        OTHER = "Other", "Other"

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="documents")
    title = models.CharField(max_length=200)
    category = models.CharField(max_length=30, choices=Category.choices, default=Category.OTHER)
    file = models.FileField(upload_to="tenant_documents/%Y/%m/", null=True, blank=True)
    file_name = models.CharField(max_length=255, blank=True)
    file_size = models.PositiveIntegerField(default=0)
    is_verified = models.BooleanField(default=False)
    verified_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="verified_hr_documents"
    )
    uploaded_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="uploaded_hr_documents"
    )
    expiry_date = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "hr2_employee_documents"
        ordering = ["-created_at"]


class EmployeeLifecycleEvent(TenantScopedModel):
    class EventType(models.TextChoices):
        HIRED = "Hired", "Hired"
        CONFIRMED = "Confirmed", "Confirmed"
        PROMOTED = "Promoted", "Promoted"
        TRANSFERRED = "Transferred", "Transferred"
        MANAGER_CHANGED = "Manager Changed", "Manager Changed"
        RESIGNED = "Resigned", "Resigned"
        TERMINATED = "Terminated", "Terminated"

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="lifecycle_events")
    event_type = models.CharField(max_length=30, choices=EventType.choices)
    effective_date = models.DateField()
    previous_value = models.CharField(max_length=255, blank=True)
    new_value = models.CharField(max_length=255, blank=True)
    remarks = models.TextField(blank=True)
    recorded_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="recorded_lifecycle_events"
    )

    class Meta:
        db_table = "hr2_lifecycle_events"
        ordering = ["-effective_date", "-created_at"]
