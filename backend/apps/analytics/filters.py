from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional, Set
from zoneinfo import ZoneInfo

from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.utils import timezone

from apps.employees.models import Department, Employee
from apps.permissions.services import user_has_permission
from apps.tenants.models import Branch


class AnalyticsFilterError(Exception):
    pass


@dataclass
class AnalyticsFilters:
    preset: str
    start_date: date
    end_date: date
    prev_start_date: date
    prev_end_date: date
    department_id: Optional[int]
    branch_id: Optional[int]
    employment_type: Optional[str]
    timezone_name: str
    today: date

    def to_dict(self) -> dict:
        return {
            "preset": self.preset,
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat(),
            "prev_start_date": self.prev_start_date.isoformat(),
            "prev_end_date": self.prev_end_date.isoformat(),
            "department": self.department_id,
            "branch": self.branch_id,
            "employment_type": self.employment_type,
        }


def _tenant_today(timezone_name: str) -> date:
    try:
        tz = ZoneInfo(timezone_name or "Asia/Kolkata")
        return timezone.now().astimezone(tz).date()
    except Exception:
        return timezone.localdate()


def _parse_iso_date(raw: Optional[str], label: str) -> Optional[date]:
    if not raw:
        return None
    try:
        return date.fromisoformat(raw.strip())
    except ValueError as exc:
        raise AnalyticsFilterError(f"Invalid {label} '{raw}'. Use YYYY-MM-DD.") from exc


def parse_analytics_filters(request, tenant) -> AnalyticsFilters:
    tz_name = getattr(tenant, "timezone", None) or "Asia/Kolkata"
    today = _tenant_today(tz_name)
    params = request.query_params
    preset = (params.get("preset") or "this_month").strip().lower()

    raw_start = _parse_iso_date(params.get("start_date"), "start_date")
    raw_end = _parse_iso_date(params.get("end_date"), "end_date")

    if raw_start and raw_end:
        start_d, end_d = raw_start, raw_end
        if preset == "this_month":
            preset = "custom"
    elif preset == "today":
        start_d = today
        end_d = today
    elif preset == "last_month":
        first_this = today.replace(day=1)
        end_d = first_this - timedelta(days=1)
        start_d = end_d.replace(day=1)
    elif preset == "last_3_months":
        m = today.month - 2
        y = today.year
        while m <= 0:
            m += 12
            y -= 1
        start_d = date(y, m, 1)
        end_d = today
    elif preset == "last_6_months":
        m = today.month - 5
        y = today.year
        while m <= 0:
            m += 12
            y -= 1
        start_d = date(y, m, 1)
        end_d = today
    elif preset == "this_year":
        start_d = date(today.year, 1, 1)
        end_d = today
    else:
        preset = "this_month"
        start_d = today.replace(day=1)
        end_d = today

    if start_d > end_d:
        raise AnalyticsFilterError("start_date cannot be after end_date.")
    if (end_d - start_d).days > 1830:
        raise AnalyticsFilterError("Custom date range cannot exceed 5 years.")

    span_days = (end_d - start_d).days + 1
    prev_end_d = start_d - timedelta(days=1)
    prev_start_d = prev_end_d - timedelta(days=span_days - 1)

    dept_id = None
    raw_dept = params.get("department")
    if raw_dept not in (None, ""):
        try:
            dept_id = int(raw_dept)
        except (TypeError, ValueError) as exc:
            raise AnalyticsFilterError("Invalid department filter.") from exc
        if not Department.objects.filter(tenant=tenant, pk=dept_id).exists():
            raise PermissionDenied("Selected department does not belong to your company.")

    branch_id = None
    raw_branch = params.get("branch")
    if raw_branch not in (None, ""):
        try:
            branch_id = int(raw_branch)
        except (TypeError, ValueError) as exc:
            raise AnalyticsFilterError("Invalid branch filter.") from exc
        if not Branch.objects.filter(tenant=tenant, pk=branch_id).exists():
            raise PermissionDenied("Selected branch does not belong to your company.")

    emp_type = (params.get("employment_type") or "").strip() or None
    if emp_type and emp_type not in dict(Employee.EmploymentType.choices):
        raise AnalyticsFilterError(f"Unsupported employment_type '{emp_type}'.")

    return AnalyticsFilters(
        preset=preset,
        start_date=start_d,
        end_date=end_d,
        prev_start_date=prev_start_d,
        prev_end_date=prev_end_d,
        department_id=dept_id,
        branch_id=branch_id,
        employment_type=emp_type,
        timezone_name=tz_name,
        today=today,
    )


@dataclass
class AnalyticsAccessScope:
    level: str  # "company" | "department" | "team" | "self"
    can_view_payroll: bool
    can_view_employees: bool
    can_view_recruitment: bool
    department_ids: Set[int]
    employee_id: Optional[int]


def get_analytics_scope(user, tenant) -> AnalyticsAccessScope:
    can_payroll = user_has_permission(user, tenant, "view_payroll")
    can_emp = user_has_permission(user, tenant, "view_employee")
    can_recruit = user_has_permission(user, tenant, "manage_recruitment") or user_has_permission(
        user, tenant, "manage_company_settings"
    )

    is_hr_or_admin = any(
        user_has_permission(user, tenant, p)
        for p in (
            "manage_company_settings",
            "manage_users",
            "add_employee",
            "edit_employee",
            "process_payroll",
            "approve_payroll",
            "manage_leave",
            "manage_attendance",
            "manage_recruitment",
        )
    ) or can_payroll

    user_roles = set(
        user.user_roles.filter(tenant=tenant, role__is_active=True).values_list("role__code", flat=True)
    )
    emp = Employee.objects.filter(tenant=tenant, user=user).first()
    headed_depts = set(
        Department.objects.filter(tenant=tenant, head_of_department__user=user).values_list("id", flat=True)
    )

    if is_hr_or_admin:
        level = "company"
    elif "DEPARTMENT_MANAGER" in user_roles or headed_depts:
        level = "department" if headed_depts else "team"
    elif "REPORTING_MANAGER" in user_roles or (
        emp and Employee.objects.filter(tenant=tenant, reporting_manager=emp).exists()
    ):
        level = "team"
    else:
        level = "self"

    return AnalyticsAccessScope(
        level=level,
        can_view_payroll=can_payroll,
        can_view_employees=can_emp,
        can_view_recruitment=can_recruit,
        department_ids=headed_depts,
        employee_id=emp.id if emp else None,
    )


def apply_employee_filters(qs, tenant, flt: AnalyticsFilters, scope: AnalyticsAccessScope, prefix: str = ""):
    p = f"{prefix}__" if prefix else ""
    qs = qs.filter(**{f"{p}tenant": tenant})

    if scope.level == "department" and scope.department_ids:
        cond = Q(**{f"{p}department_id__in": scope.department_ids})
        if scope.employee_id:
            cond = cond | Q(**{f"{p}reporting_manager_id": scope.employee_id}) | Q(**{f"{p}pk": scope.employee_id})
        qs = qs.filter(cond)
    elif scope.level == "team":
        if scope.employee_id:
            qs = qs.filter(Q(**{f"{p}reporting_manager_id": scope.employee_id}) | Q(**{f"{p}pk": scope.employee_id}))
        else:
            return qs.none()
    elif scope.level == "self":
        if scope.employee_id:
            qs = qs.filter(**{f"{p}pk": scope.employee_id})
        else:
            return qs.none()

    if flt.department_id is not None:
        qs = qs.filter(**{f"{p}department_id": flt.department_id})
    if flt.branch_id is not None:
        qs = qs.filter(**{f"{p}branch_id": flt.branch_id})
    if flt.employment_type:
        qs = qs.filter(**{f"{p}employment_type": flt.employment_type})
    return qs
