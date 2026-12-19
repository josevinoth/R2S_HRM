from decimal import Decimal
from django.db import models

from apps.core.models import TenantScopedModel


class Shift(TenantScopedModel):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=30)
    start_time = models.TimeField()
    end_time = models.TimeField()
    grace_minutes = models.PositiveIntegerField(default=15)
    half_day_hours = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal("4.00"))
    full_day_hours = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal("8.00"))
    weekly_off_days = models.JSONField(default=list, help_text='e.g. ["Saturday", "Sunday"]')
    is_default = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "att_shifts"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "code"], name="uq_att_shift_tenant_code")
        ]

    def __str__(self):
        return f"{self.name} ({self.start_time}-{self.end_time})"


class EmployeeShiftAssignment(TenantScopedModel):
    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="shift_assignments"
    )
    shift = models.ForeignKey(Shift, on_delete=models.PROTECT, related_name="assignments")
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "att_shift_assignments"
        ordering = ["-effective_from"]
        indexes = [models.Index(fields=["tenant", "employee", "is_active"])]


class Holiday(TenantScopedModel):
    class HolidayType(models.TextChoices):
        NATIONAL = "National", "National Holiday"
        REGIONAL = "Regional", "Regional Holiday"
        COMPANY = "Company", "Company Holiday"

    name = models.CharField(max_length=150)
    date = models.DateField(db_index=True)
    holiday_type = models.CharField(max_length=20, choices=HolidayType.choices, default=HolidayType.COMPANY)
    branch = models.ForeignKey(
        "tenants.Branch", on_delete=models.SET_NULL, null=True, blank=True, related_name="holidays"
    )
    is_optional = models.BooleanField(default=False)

    class Meta:
        db_table = "att_holidays"
        ordering = ["date"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "date", "name"], name="uq_att_holiday_tenant_date_name"
            )
        ]


class AttendanceLog(TenantScopedModel):
    class Status(models.TextChoices):
        PRESENT = "Present", "Present"
        LATE = "Late", "Late"
        HALF_DAY = "Half Day", "Half Day"
        ABSENT = "Absent", "Absent"
        ON_LEAVE = "On Leave", "On Leave"
        HOLIDAY = "Holiday", "Holiday"
        WEEKEND = "Weekend", "Weekend"

    class Source(models.TextChoices):
        WEB = "Web", "Web Punch"
        MOBILE = "Mobile", "Mobile Punch"
        BIOMETRIC = "Biometric", "Biometric"
        TIMESHEET = "Timesheet", "Timesheet"
        REGULARIZED = "Regularized", "Regularized"

    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="att_logs"
    )
    attendance_date = models.DateField(db_index=True)
    shift = models.ForeignKey(Shift, on_delete=models.SET_NULL, null=True, blank=True)
    check_in = models.DateTimeField(null=True, blank=True)
    check_out = models.DateTimeField(null=True, blank=True)
    work_hours = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PRESENT)
    is_late = models.BooleanField(default=False)
    late_minutes = models.PositiveIntegerField(default=0)
    source = models.CharField(max_length=20, choices=Source.choices, default=Source.WEB)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    remarks = models.TextField(blank=True)

    class Meta:
        db_table = "att_logs"
        ordering = ["-attendance_date", "employee__employee_code"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "employee", "attendance_date"],
                name="uq_att_log_tenant_emp_date",
            )
        ]
        indexes = [models.Index(fields=["tenant", "attendance_date", "status"])]


class AttendanceRegularization(TenantScopedModel):
    class Status(models.TextChoices):
        PENDING = "Pending", "Pending"
        APPROVED = "Approved", "Approved"
        REJECTED = "Rejected", "Rejected"

    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="regularization_requests"
    )
    attendance_date = models.DateField()
    requested_check_in = models.DateTimeField()
    requested_check_out = models.DateTimeField()
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    reviewed_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_regularizations"
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_remarks = models.TextField(blank=True)

    class Meta:
        db_table = "att_regularizations"
        ordering = ["-created_at"]


class Timesheet(TenantScopedModel):
    class Status(models.TextChoices):
        DRAFT = "Draft", "Draft"
        SUBMITTED = "Submitted", "Submitted"
        APPROVED = "Approved", "Approved"
        REJECTED = "Rejected", "Rejected"

    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="timesheets"
    )
    week_start_date = models.DateField(db_index=True)
    week_end_date = models.DateField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT, db_index=True)
    total_hours = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("0.00"))
    billable_hours = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("0.00"))
    notes = models.TextField(blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_timesheets"
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_remarks = models.TextField(blank=True)

    class Meta:
        db_table = "att_timesheets"
        ordering = ["-week_start_date", "employee__employee_code"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "employee", "week_start_date"],
                name="uq_att_timesheet_tenant_emp_week",
            )
        ]

    def __str__(self):
        return f"{self.employee.employee_code} ({self.week_start_date} - {self.week_end_date})"


class TimesheetEntry(TenantScopedModel):
    timesheet = models.ForeignKey(
        Timesheet, on_delete=models.CASCADE, related_name="entries"
    )
    work_date = models.DateField(db_index=True)
    project_name = models.CharField(max_length=150, default="General Work")
    task_description = models.CharField(max_length=255)
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)
    hours_worked = models.DecimalField(max_digits=5, decimal_places=2)
    is_billable = models.BooleanField(default=True)

    class Meta:
        db_table = "att_timesheet_entries"
        ordering = ["work_date", "id"]
        indexes = [models.Index(fields=["tenant", "timesheet", "work_date"])]
