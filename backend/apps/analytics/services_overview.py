from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncMonth

from apps.analytics.filters import AnalyticsAccessScope, AnalyticsFilters, apply_employee_filters
from apps.attendance.models import AttendanceLog
from apps.employees.models import Department, Employee
from apps.leaves.models import LeaveRequest
from apps.payroll.models import PayrollRun, Payslip
from apps.subscriptions.services import SubscriptionService
from apps.tenants.models import Branch

ACTIVE_STATUSES = [
    Employee.EmploymentStatus.ACTIVE,
    Employee.EmploymentStatus.PROBATION,
    Employee.EmploymentStatus.NOTICE_PERIOD,
]
EXITED_STATUSES = [
    Employee.EmploymentStatus.TERMINATED,
    Employee.EmploymentStatus.INACTIVE,
]
FINALIZED_PAYROLL_STATUSES = [
    PayrollRun.Status.APPROVED,
    PayrollRun.Status.PAID,
    PayrollRun.Status.LOCKED,
]


def _pct_change(current: Decimal, previous: Decimal) -> Optional[float]:
    if previous is None or previous == 0:
        return None
    diff = ((current - previous) / previous) * Decimal("100")
    return float(diff.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def _active_as_of(qs, on_date: date):
    return (
        qs.filter(employment_status__in=ACTIVE_STATUSES)
        .filter(Q(date_of_joining__isnull=True) | Q(date_of_joining__lte=on_date))
        .filter(Q(exit_date__isnull=True) | Q(exit_date__gt=on_date))
    )


def _completed_years(start_d: date, end_d: date) -> int:
    years = end_d.year - start_d.year
    if (end_d.month, end_d.day) < (start_d.month, start_d.day):
        years -= 1
    return max(0, years)


def _month_iter(start_d: date, end_d: date) -> list[tuple[int, int, str]]:
    out = []
    y, m = start_d.year, start_d.month
    while (y, m) <= (end_d.year, end_d.month):
        out.append((y, m, f"{y}-{m:02d}"))
        if m == 12:
            y += 1
            m = 1
        else:
            m += 1
    return out


def _year_month_pairs(start_d: date, end_d: date) -> list[tuple[int, int]]:
    return [(y, m) for y, m, _ in _month_iter(start_d, end_d)]


def _payroll_gross_for_period(
    tenant, flt: AnalyticsFilters, scope: AnalyticsAccessScope, start_d: date, end_d: date
) -> Optional[Decimal]:
    if not scope.can_view_payroll or not SubscriptionService.is_module_enabled(tenant, "PAYROLL"):
        return None

    ym_list = _year_month_pairs(start_d, end_d)
    ym_q = Q()
    for y, m in ym_list:
        ym_q |= Q(year=y, month=m)

    runs = PayrollRun.objects.filter(tenant=tenant, status__in=FINALIZED_PAYROLL_STATUSES).filter(ym_q)
    if not runs.exists():
        return Decimal("0.00")

    needs_payslip_scope = (
        scope.level != "company"
        or flt.department_id is not None
        or flt.branch_id is not None
        or flt.employment_type is not None
    )
    if not needs_payslip_scope:
        total = runs.aggregate(total=Sum("total_gross"))["total"] or Decimal("0.00")
        return Decimal(total).quantize(Decimal("0.01"))

    payslips = Payslip.objects.filter(tenant=tenant, payroll_run__in=runs)
    payslips = apply_employee_filters(payslips, tenant, flt, scope, prefix="employee")
    total = payslips.aggregate(total=Sum("gross_earnings"))["total"] or Decimal("0.00")
    return Decimal(total).quantize(Decimal("0.01"))


def get_analytics_meta(tenant, user, scope: AnalyticsAccessScope) -> dict:
    depts = Department.objects.filter(tenant=tenant, is_active=True).order_by("name")
    if scope.level == "department" and scope.department_ids:
        depts = depts.filter(id__in=scope.department_ids)

    branches = Branch.objects.filter(tenant=tenant, is_active=True).order_by("name")
    enabled_modules = {
        code: SubscriptionService.is_module_enabled(tenant, code)
        for code in ("CORE_HR", "ATTENDANCE", "LEAVE", "PAYROLL", "RECRUITMENT", "PERFORMANCE", "LEARNING", "REPORTS")
    }
    return {
        "company_name": tenant.company_name,
        "timezone": tenant.timezone or "Asia/Kolkata",
        "currency": tenant.currency or "INR",
        "scope": scope.level,
        "permissions": {
            "can_view_payroll": scope.can_view_payroll,
            "can_view_employees": scope.can_view_employees,
            "can_view_recruitment": scope.can_view_recruitment,
        },
        "enabled_modules": enabled_modules,
        "departments": [{"id": d.id, "name": d.name, "code": d.code} for d in depts],
        "branches": [{"id": b.id, "name": b.name, "code": b.code} for b in branches],
        "employment_types": [c[0] for c in Employee.EmploymentType.choices],
    }


def get_overview_data(tenant, user, flt: AnalyticsFilters, scope: AnalyticsAccessScope) -> dict:
    emp_qs = apply_employee_filters(Employee.objects.all(), tenant, flt, scope)

    # 1. Total Active Employees (as of reporting end_date vs prev_end_date)
    active_curr = _active_as_of(emp_qs, flt.end_date).count()
    active_prev = _active_as_of(emp_qs, flt.prev_end_date).count()

    # Reference date for "Today" attendance/leave cards: reporting_date = min(flt.today, flt.end_date)
    rep_date = min(flt.today, flt.end_date)
    prev_rep_date = flt.prev_end_date

    att_enabled = SubscriptionService.is_module_enabled(tenant, "ATTENDANCE")
    leave_enabled = SubscriptionService.is_module_enabled(tenant, "LEAVE")

    if att_enabled:
        att_base = apply_employee_filters(AttendanceLog.objects.all(), tenant, flt, scope, prefix="employee")
        present_curr = att_base.filter(
            attendance_date=rep_date,
            status__in=[AttendanceLog.Status.PRESENT, AttendanceLog.Status.LATE, AttendanceLog.Status.HALF_DAY],
        ).count()
        present_prev = att_base.filter(
            attendance_date=prev_rep_date,
            status__in=[AttendanceLog.Status.PRESENT, AttendanceLog.Status.LATE, AttendanceLog.Status.HALF_DAY],
        ).count()

        # Absent: ONLY explicit Absent logs — never classify missing logs as Absent
        absent_curr = att_base.filter(attendance_date=rep_date, status=AttendanceLog.Status.ABSENT).count()
        absent_prev = att_base.filter(attendance_date=prev_rep_date, status=AttendanceLog.Status.ABSENT).count()
    else:
        present_curr = present_prev = absent_curr = absent_prev = None

    if leave_enabled:
        lv_base = apply_employee_filters(LeaveRequest.objects.all(), tenant, flt, scope, prefix="employee")
        on_leave_curr = (
            lv_base.filter(status=LeaveRequest.Status.APPROVED, start_date__lte=rep_date, end_date__gte=rep_date)
            .values("employee_id")
            .distinct()
            .count()
        )
        on_leave_prev = (
            lv_base.filter(status=LeaveRequest.Status.APPROVED, start_date__lte=prev_rep_date, end_date__gte=prev_rep_date)
            .values("employee_id")
            .distinct()
            .count()
        )
    else:
        on_leave_curr = on_leave_prev = None

    # 5. New Joiners in period
    joiners_curr = emp_qs.filter(date_of_joining__gte=flt.start_date, date_of_joining__lte=flt.end_date).count()
    joiners_prev = emp_qs.filter(date_of_joining__gte=flt.prev_start_date, date_of_joining__lte=flt.prev_end_date).count()

    # 6. Employees Exited in period
    exits_curr_qs = emp_qs.filter(
        exit_date__gte=flt.start_date,
        exit_date__lte=flt.end_date,
        employment_status__in=EXITED_STATUSES,
    )
    exits_prev_qs = emp_qs.filter(
        exit_date__gte=flt.prev_start_date,
        exit_date__lte=flt.prev_end_date,
        employment_status__in=EXITED_STATUSES,
    )
    exits_curr = exits_curr_qs.count()
    exits_prev = exits_prev_qs.count()

    # 7. Monthly Gross Payroll (Finalized runs in selected period)
    payroll_curr = _payroll_gross_for_period(tenant, flt, scope, flt.start_date, flt.end_date)
    payroll_prev = _payroll_gross_for_period(tenant, flt, scope, flt.prev_start_date, flt.prev_end_date)

    # 8. Attrition Rate = (Exits / ((Opening + Closing)/2)) * 100
    def _attrition(exits: int, s_d: date, e_d: date) -> Optional[float]:
        opening = _active_as_of(emp_qs, s_d).count()
        closing = _active_as_of(emp_qs, e_d).count()
        avg_hc = (Decimal(opening) + Decimal(closing)) / Decimal("2")
        if avg_hc <= Decimal("0"):
            return None
        rate = (Decimal(exits) / avg_hc) * Decimal("100")
        return float(rate.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

    attr_curr = _attrition(exits_curr, flt.start_date, flt.end_date)
    attr_prev = _attrition(exits_prev, flt.prev_start_date, flt.prev_end_date)
    attr_delta = (
        round(attr_curr - attr_prev, 2) if (attr_curr is not None and attr_prev is not None) else None
    )

    kpis = [
        {
            "key": "active_employees",
            "title": "Total Active Employees",
            "value": active_curr,
            "formatted_value": str(active_curr),
            "previous_value": active_prev,
            "change_percent": _pct_change(Decimal(active_curr), Decimal(active_prev)),
            "positive_is_good": True,
            "tooltip": f"Employees in Active, Probation, or Notice Period status as of {flt.end_date.isoformat()}.",
            "available": True,
        },
        {
            "key": "present_today",
            "title": "Present Today",
            "value": present_curr,
            "formatted_value": str(present_curr) if present_curr is not None else "N/A",
            "previous_value": present_prev,
            "change_percent": (
                _pct_change(Decimal(present_curr), Decimal(present_prev))
                if present_curr is not None and present_prev is not None
                else None
            ),
            "positive_is_good": True,
            "tooltip": f"Attendance logs marked Present, Late, or Half Day on {rep_date.isoformat()}.",
            "available": att_enabled,
        },
        {
            "key": "absent_today",
            "title": "Absent Today",
            "value": absent_curr,
            "formatted_value": str(absent_curr) if absent_curr is not None else "N/A",
            "previous_value": absent_prev,
            "change_percent": (
                _pct_change(Decimal(absent_curr), Decimal(absent_prev))
                if absent_curr is not None and absent_prev is not None
                else None
            ),
            "positive_is_good": False,
            "tooltip": f"Explicit Absent attendance logs on {rep_date.isoformat()} (unmarked staff are not auto-marked absent).",
            "available": att_enabled,
        },
        {
            "key": "on_leave_today",
            "title": "On Approved Leave",
            "value": on_leave_curr,
            "formatted_value": str(on_leave_curr) if on_leave_curr is not None else "N/A",
            "previous_value": on_leave_prev,
            "change_percent": (
                _pct_change(Decimal(on_leave_curr), Decimal(on_leave_prev))
                if on_leave_curr is not None and on_leave_prev is not None
                else None
            ),
            "positive_is_good": True,
            "tooltip": f"Distinct employees with Approved leave covering {rep_date.isoformat()}.",
            "available": leave_enabled,
        },
        {
            "key": "new_joiners",
            "title": "New Joiners",
            "value": joiners_curr,
            "formatted_value": str(joiners_curr),
            "previous_value": joiners_prev,
            "change_percent": _pct_change(Decimal(joiners_curr), Decimal(joiners_prev)),
            "positive_is_good": True,
            "tooltip": f"Employees with joining date between {flt.start_date.isoformat()} and {flt.end_date.isoformat()}.",
            "available": True,
        },
        {
            "key": "employees_exited",
            "title": "Employees Exited",
            "value": exits_curr,
            "formatted_value": str(exits_curr),
            "previous_value": exits_prev,
            "change_percent": _pct_change(Decimal(exits_curr), Decimal(exits_prev)),
            "positive_is_good": False,
            "tooltip": f"Terminated/Inactive employees with exit date between {flt.start_date.isoformat()} and {flt.end_date.isoformat()}.",
            "available": True,
        },
        {
            "key": "monthly_gross_payroll",
            "title": "Monthly Gross Payroll",
            "value": float(payroll_curr) if payroll_curr is not None else None,
            "formatted_value": f"₹{payroll_curr:,.2f}" if payroll_curr is not None else "Restricted",
            "previous_value": float(payroll_prev) if payroll_prev is not None else None,
            "change_percent": (
                _pct_change(payroll_curr, payroll_prev)
                if payroll_curr is not None and payroll_prev is not None
                else None
            ),
            "positive_is_good": True,
            "tooltip": (
                "Finalized payroll gross earnings (Approved, Paid, or Locked runs) in the selected period."
                if scope.can_view_payroll
                else "Requires view_payroll permission."
            ),
            "available": scope.can_view_payroll and SubscriptionService.is_module_enabled(tenant, "PAYROLL"),
            "restricted": not scope.can_view_payroll,
        },
        {
            "key": "attrition_rate",
            "title": "Employee Attrition Rate",
            "value": attr_curr,
            "formatted_value": f"{attr_curr:.2f}%" if attr_curr is not None else "N/A",
            "previous_value": attr_prev,
            "change_percent": attr_delta,
            "positive_is_good": False,
            "tooltip": "Formula: (Exits in period / ((Opening + Closing Active Headcount) / 2)) × 100.",
            "available": attr_curr is not None,
        },
    ]

    # Executive summary mini snapshots (headcount by dept + recent joining vs exit)
    wf = get_workforce_data(tenant, user, flt, scope)
    return {
        "reporting_date": rep_date.isoformat(),
        "kpis": kpis,
        "headcount_by_department": wf["headcount_by_department"],
        "gender_distribution": wf["gender_distribution"],
        "joining_vs_attrition": [
            {
                "month": j["month"],
                "joined": j["count"],
                "exited": next((a["count"] for a in wf["attrition_trend"] if a["month"] == j["month"]), 0),
            }
            for j in wf["joining_trend"]
        ],
    }


def get_workforce_data(tenant, user, flt: AnalyticsFilters, scope: AnalyticsAccessScope) -> dict:
    emp_qs = apply_employee_filters(Employee.objects.all(), tenant, flt, scope)
    active_qs = _active_as_of(emp_qs, flt.end_date)

    # Report 1: Headcount by Department
    dept_rows = (
        active_qs.values("department_id", "department__name")
        .annotate(count=Count("id"))
        .order_by("-count", "department__name")
    )
    headcount_by_dept = [
        {
            "department_id": r["department_id"],
            "department": r["department__name"] or "Unassigned",
            "count": r["count"],
        }
        for r in dept_rows
    ]

    # Report 2: Gender Distribution (no inference from names)
    gender_rows = active_qs.values("gender").annotate(count=Count("id")).order_by("-count")
    gender_dist = [
        {"gender": (r["gender"] or "").strip() or "Unknown / Not Specified", "count": r["count"]}
        for r in gender_rows
    ]

    # Report 3: Employment Type Distribution
    etype_rows = active_qs.values("employment_type").annotate(count=Count("id")).order_by("-count")
    etype_dist = [
        {"employment_type": r["employment_type"] or "Unspecified", "count": r["count"]}
        for r in etype_rows
    ]

    # Months skeleton across selected range (using actual dates; zero only on empty months of an existing range)
    months = _month_iter(flt.start_date, flt.end_date)

    # Report 4: Monthly Joining Trend
    join_qs = emp_qs.filter(date_of_joining__gte=flt.start_date, date_of_joining__lte=flt.end_date)
    join_map = {}
    for row in join_qs.annotate(m=TruncMonth("date_of_joining")).values("m").annotate(count=Count("id")):
        if row["m"]:
            join_map[row["m"].strftime("%Y-%m")] = row["count"]
    joining_trend = [{"month": lbl, "count": join_map.get(lbl, 0)} for _, _, lbl in months]

    # Report 5: Employee Attrition Trend
    exit_qs = emp_qs.filter(
        exit_date__gte=flt.start_date,
        exit_date__lte=flt.end_date,
        employment_status__in=EXITED_STATUSES,
    )
    exit_map = {}
    for row in exit_qs.annotate(m=TruncMonth("exit_date")).values("m").annotate(count=Count("id")):
        if row["m"]:
            exit_map[row["m"].strftime("%Y-%m")] = row["count"]
    attrition_trend = [{"month": lbl, "count": exit_map.get(lbl, 0)} for _, _, lbl in months]

    # Report 6: Experience Distribution (completed duration vs reporting end_date)
    exp_buckets = {
        "Less than 1 year": 0,
        "1–3 years": 0,
        "3–5 years": 0,
        "5–10 years": 0,
        "Above 10 years": 0,
    }
    excluded_missing_doj = 0
    for doj in active_qs.values_list("date_of_joining", flat=True):
        if not doj or doj > flt.end_date:
            excluded_missing_doj += 1
            continue
        yrs = _completed_years(doj, flt.end_date)
        if yrs < 1:
            exp_buckets["Less than 1 year"] += 1
        elif yrs < 3:
            exp_buckets["1–3 years"] += 1
        elif yrs < 5:
            exp_buckets["3–5 years"] += 1
        elif yrs < 10:
            exp_buckets["5–10 years"] += 1
        else:
            exp_buckets["Above 10 years"] += 1

    # Report 7: Branch Distribution
    branch_rows = active_qs.values("branch__name").annotate(count=Count("id")).order_by("-count")
    branch_dist = [{"branch": r["branch__name"] or "Unassigned", "count": r["count"]} for r in branch_rows]

    # Report 8: Age Distribution (excludes missing/future DOB and discloses excluded count)
    age_buckets = {
        "Below 25": 0,
        "25–30": 0,
        "31–40": 0,
        "41–50": 0,
        "Above 50": 0,
    }
    excluded_missing_dob = 0
    for dob in active_qs.values_list("date_of_birth", flat=True):
        if not dob or dob >= flt.end_date:
            excluded_missing_dob += 1
            continue
        age = _completed_years(dob, flt.end_date)
        if age < 25:
            age_buckets["Below 25"] += 1
        elif age <= 30:
            age_buckets["25–30"] += 1
        elif age <= 40:
            age_buckets["31–40"] += 1
        elif age <= 50:
            age_buckets["41–50"] += 1
        else:
            age_buckets["Above 50"] += 1

    return {
        "can_drill_down": scope.can_view_employees,
        "total_active": active_qs.count(),
        "headcount_by_department": headcount_by_dept,
        "gender_distribution": gender_dist,
        "employment_type_distribution": etype_dist,
        "joining_trend": joining_trend,
        "attrition_trend": attrition_trend,
        "experience_distribution": [{"bracket": k, "count": v} for k, v in exp_buckets.items()],
        "excluded_missing_doj": excluded_missing_doj,
        "branch_distribution": branch_dist,
        "age_distribution": [{"bracket": k, "count": v} for k, v in age_buckets.items()],
        "excluded_missing_dob": excluded_missing_dob,
    }
