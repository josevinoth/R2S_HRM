from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from zoneinfo import ZoneInfo

from django.db.models import Avg, Count, Q, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from apps.analytics.filters import AnalyticsAccessScope, AnalyticsFilters, apply_employee_filters
from apps.analytics.services_overview import ACTIVE_STATUSES, _active_as_of, _month_iter
from apps.attendance.models import (
    AttendanceLog,
    AttendanceRegularization,
    EmployeeShiftAssignment,
    Holiday,
    Shift,
)
from apps.employees.models import Employee
from apps.leaves.models import LeaveBalance, LeaveRequest
from apps.subscriptions.services import SubscriptionService

PRESENT_STATUSES = [AttendanceLog.Status.PRESENT, AttendanceLog.Status.LATE, AttendanceLog.Status.HALF_DAY]


def _pct(num: int, den: int):
    if den <= 0:
        return None
    return float(((Decimal(num) / Decimal(den)) * Decimal("100")).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def _load_schedule_context(tenant, emp_ids: list[int], start_d: date, end_d: date):
    default_shift = Shift.objects.filter(tenant=tenant, is_default=True, is_active=True).first()
    assignments = list(
        EmployeeShiftAssignment.objects.select_related("shift")
        .filter(tenant=tenant, employee_id__in=emp_ids, is_active=True, effective_from__lte=end_d)
        .filter(Q(effective_to__isnull=True) | Q(effective_to__gte=start_d))
        .order_by("-effective_from")
    )
    assign_by_emp = defaultdict(list)
    for a in assignments:
        assign_by_emp[a.employee_id].append(a)

    holidays = list(Holiday.objects.filter(tenant=tenant, date__gte=start_d, date__lte=end_d))
    hol_all = {h.date for h in holidays if h.branch_id is None}
    hol_by_branch = defaultdict(set)
    for h in holidays:
        if h.branch_id is not None:
            hol_by_branch[h.branch_id].add(h.date)

    return default_shift, assign_by_emp, hol_all, hol_by_branch


def _is_scheduled_day(emp_row: dict, d: date, default_shift, assign_by_emp, hol_all, hol_by_branch) -> bool:
    doj = emp_row["date_of_joining"]
    exit_d = emp_row["exit_date"]
    if doj and doj > d:
        return False
    if exit_d and exit_d <= d:
        return False
    if d in hol_all or (emp_row["branch_id"] and d in hol_by_branch.get(emp_row["branch_id"], set())):
        return False

    shift = None
    for a in assign_by_emp.get(emp_row["id"], ()):
        if a.effective_from <= d and (a.effective_to is None or a.effective_to >= d):
            shift = a.shift
            break
    if shift is None:
        shift = default_shift

    weekly_offs = set(shift.weekly_off_days or []) if shift else {"Saturday", "Sunday"}
    weekday_name = d.strftime("%A")
    return weekday_name not in weekly_offs


def get_attendance_data(
    tenant,
    user,
    flt: AnalyticsFilters,
    scope: AnalyticsAccessScope,
    page: int = 1,
    page_size: int = 15,
) -> dict:
    if not SubscriptionService.is_module_enabled(tenant, "ATTENDANCE"):
        return {"available": False, "reason": "Attendance module is not enabled in your subscription plan."}

    emp_qs = apply_employee_filters(Employee.objects.all(), tenant, flt, scope)
    emp_rows = list(
        emp_qs.filter(employment_status__in=ACTIVE_STATUSES).values(
            "id", "employee_code", "first_name", "last_name", "department__name", "branch_id", "date_of_joining", "exit_date"
        )
    )
    emp_ids = [e["id"] for e in emp_rows]
    emp_by_id = {e["id"]: e for e in emp_rows}

    rep_date = min(flt.today, flt.end_date)
    # Limit daily calendar schedule scan to a safe bounded range (<= 366 days) inside reporting window
    sched_start = max(flt.start_date, flt.end_date - timedelta(days=365))
    sched_end = min(flt.end_date, flt.today)
    if sched_start > sched_end:
        sched_start = sched_end

    default_shift, assign_by_emp, hol_all, hol_by_branch = _load_schedule_context(
        tenant, emp_ids, min(sched_start, rep_date), max(sched_end, rep_date)
    )

    att_logs = apply_employee_filters(
        AttendanceLog.objects.select_related("employee", "employee__department", "shift").filter(
            attendance_date__gte=flt.start_date,
            attendance_date__lte=flt.end_date,
        ),
        tenant,
        flt,
        scope,
        prefix="employee",
    )

    # Report 9: Reporting Date Overview (using eligible scheduled headcount)
    rep_scheduled_ids = {
        e["id"] for e in emp_rows if _is_scheduled_day(e, rep_date, default_shift, assign_by_emp, hol_all, hol_by_branch)
    }
    rep_logs = AttendanceLog.objects.filter(
        tenant=tenant, employee_id__in=emp_ids, attendance_date=rep_date
    )
    rep_present = rep_logs.filter(status__in=PRESENT_STATUSES).count()
    rep_absent = rep_logs.filter(status=AttendanceLog.Status.ABSENT).count()
    rep_leave = (
        LeaveRequest.objects.filter(
            tenant=tenant,
            employee_id__in=emp_ids,
            status=LeaveRequest.Status.APPROVED,
            start_date__lte=rep_date,
            end_date__gte=rep_date,
        )
        .values("employee_id")
        .distinct()
        .count()
    )
    # Report 10 & 11: Monthly & Department Attendance % using eligible scheduled employee-days
    sched_by_month = defaultdict(int)
    sched_by_dept = defaultdict(int)
    if emp_rows and sched_start <= sched_end:
        cur = sched_start
        while cur <= sched_end:
            m_key = cur.strftime("%Y-%m")
            for e in emp_rows:
                if _is_scheduled_day(e, cur, default_shift, assign_by_emp, hol_all, hol_by_branch):
                    sched_by_month[m_key] += 1
                    dept_name = e["department__name"] or "Unassigned"
                    sched_by_dept[dept_name] += 1
            cur += timedelta(days=1)

    present_by_month = {}
    for row in (
        att_logs.filter(status__in=PRESENT_STATUSES)
        .annotate(m=TruncMonth("attendance_date"))
        .values("m")
        .annotate(cnt=Count("id"))
    ):
        if row["m"]:
            present_by_month[row["m"].strftime("%Y-%m")] = row["cnt"]

    monthly_trend = []
    for _, _, m_lbl in _month_iter(flt.start_date, flt.end_date):
        p_cnt = present_by_month.get(m_lbl, 0)
        s_cnt = sched_by_month.get(m_lbl, 0)
        monthly_trend.append(
            {
                "month": m_lbl,
                "present_days": p_cnt,
                "scheduled_days": s_cnt,
                "attendance_percentage": _pct(p_cnt, s_cnt),
            }
        )

    present_by_dept = {}
    for row in (
        att_logs.filter(status__in=PRESENT_STATUSES)
        .values("employee__department__name")
        .annotate(cnt=Count("id"))
    ):
        present_by_dept[row["employee__department__name"] or "Unassigned"] = row["cnt"]

    all_depts = sorted(set(sched_by_dept.keys()) | set(present_by_dept.keys()))
    department_attendance = [
        {
            "department": d_name,
            "present_days": present_by_dept.get(d_name, 0),
            "scheduled_days": sched_by_dept.get(d_name, 0),
            "attendance_percentage": _pct(present_by_dept.get(d_name, 0), sched_by_dept.get(d_name, 0)),
        }
        for d_name in all_depts
    ]

    # Report 12: Late Arrival Analysis (by month & by department)
    late_qs = att_logs.filter(Q(is_late=True) | Q(status=AttendanceLog.Status.LATE))
    late_month_map = {}
    for row in late_qs.annotate(m=TruncMonth("attendance_date")).values("m").annotate(cnt=Count("id"), avg_min=Avg("late_minutes")):
        if row["m"]:
            late_month_map[row["m"].strftime("%Y-%m")] = {
                "count": row["cnt"],
                "avg_late_minutes": round(float(row["avg_min"] or 0), 1),
            }
    late_by_month = [
        {
            "month": m_lbl,
            "count": late_month_map.get(m_lbl, {}).get("count", 0),
            "avg_late_minutes": late_month_map.get(m_lbl, {}).get("avg_late_minutes", 0),
        }
        for _, _, m_lbl in _month_iter(flt.start_date, flt.end_date)
    ]
    late_by_dept = [
        {
            "department": row["employee__department__name"] or "Unassigned",
            "count": row["cnt"],
            "avg_late_minutes": round(float(row["avg_min"] or 0), 1),
        }
        for row in late_qs.values("employee__department__name").annotate(cnt=Count("id"), avg_min=Avg("late_minutes")).order_by("-cnt")
    ]

    # Report 14: Attendance Exceptions (paginated)
    tz = ZoneInfo(flt.timezone_name or "Asia/Kolkata")
    exception_rows = []
    candidate_logs = list(
        att_logs.filter(
            Q(is_late=True)
            | Q(status__in=[AttendanceLog.Status.LATE, AttendanceLog.Status.HALF_DAY, AttendanceLog.Status.ABSENT])
            | Q(check_in__isnull=False, check_out__isnull=True)
            | Q(check_out__isnull=False, shift__isnull=False)
        ).order_by("-attendance_date", "employee__employee_code")[:400]
    )
    for log in candidate_logs:
        exc_type = None
        if log.status == AttendanceLog.Status.ABSENT:
            exc_type = "Absent"
        elif log.check_in is not None and log.check_out is None and log.attendance_date < flt.today:
            exc_type = "Missing Punch-Out"
        elif log.is_late or log.status == AttendanceLog.Status.LATE:
            exc_type = f"Late Arrival ({log.late_minutes}m)"
        elif log.status == AttendanceLog.Status.HALF_DAY:
            exc_type = "Half Day"
        elif log.check_out is not None and log.shift is not None:
            out_local = log.check_out.astimezone(tz) if timezone.is_aware(log.check_out) else log.check_out
            shift_end_dt = datetime.combine(log.attendance_date, log.shift.end_time)
            if out_local.replace(tzinfo=None) < shift_end_dt and log.shift.start_time < log.shift.end_time:
                exc_type = "Early Departure"
        if exc_type:
            exception_rows.append(
                {
                    "employee_id": log.employee.employee_code,
                    "employee_name": log.employee.full_name,
                    "department": log.employee.department.name if log.employee.department else "Unassigned",
                    "date": log.attendance_date.isoformat(),
                    "exception_type": exc_type,
                    "status": log.status,
                }
            )

    pending_regs = apply_employee_filters(
        AttendanceRegularization.objects.select_related("employee", "employee__department").filter(
            attendance_date__gte=flt.start_date,
            attendance_date__lte=flt.end_date,
            status=AttendanceRegularization.Status.PENDING,
        ),
        tenant,
        flt,
        scope,
        prefix="employee",
    ).order_by("-attendance_date")[:100]
    for reg in pending_regs:
        exception_rows.append(
            {
                "employee_id": reg.employee.employee_code,
                "employee_name": reg.employee.full_name,
                "department": reg.employee.department.name if reg.employee.department else "Unassigned",
                "date": reg.attendance_date.isoformat(),
                "exception_type": "Pending Regularization",
                "status": reg.status,
            }
        )

    exception_rows.sort(key=lambda r: r["date"], reverse=True)
    total_exc = len(exception_rows)
    start_idx = max(0, (page - 1) * page_size)
    paginated_exc = exception_rows[start_idx : start_idx + page_size]

    return {
        "available": True,
        "today_overview": {
            "reporting_date": rep_date.isoformat(),
            "scheduled": len(rep_scheduled_ids),
            "present": rep_present,
            "absent": rep_absent,
            "on_leave": rep_leave,
            "attendance_percentage": _pct(rep_present, len(rep_scheduled_ids)),
        },
        "monthly_attendance_trend": monthly_trend,
        "department_attendance": department_attendance,
        "late_arrival_analysis": {
            "by_month": late_by_month,
            "by_department": late_by_dept,
        },
        "overtime_hours": {
            "available": False,
            "reason": "Approved overtime hours tracking is not configured on AttendanceLog.",
            "data": [],
        },
        "exceptions": {
            "results": paginated_exc,
            "total": total_exc,
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, (total_exc + page_size - 1) // page_size),
        },
    }


def get_leave_data(
    tenant,
    user,
    flt: AnalyticsFilters,
    scope: AnalyticsAccessScope,
    page: int = 1,
    page_size: int = 15,
) -> dict:
    if not SubscriptionService.is_module_enabled(tenant, "LEAVE"):
        return {"available": False, "reason": "Leave module is not enabled in your subscription plan."}

    target_year = flt.end_date.year
    bal_qs = apply_employee_filters(
        LeaveBalance.objects.select_related("employee", "employee__department", "leave_type").filter(year=target_year),
        tenant,
        flt,
        scope,
        prefix="employee",
    )

    # Report 15: Leave Utilization (utilized vs available from LeaveBalance)
    bal_agg = bal_qs.aggregate(
        allocated=Sum("allocated"),
        carried=Sum("carried_forward"),
        used=Sum("used"),
        pending=Sum("pending"),
    )
    total_allocated = Decimal(bal_agg["allocated"] or 0) + Decimal(bal_agg["carried"] or 0)
    total_used = Decimal(bal_agg["used"] or 0)
    total_pending = Decimal(bal_agg["pending"] or 0)
    total_avail = max(Decimal("0.00"), total_allocated - (total_used + total_pending))

    leave_utilization = {
        "year": target_year,
        "utilized": float(total_used),
        "pending_reserved": float(total_pending),
        "available": float(total_avail),
        "total_entitled": float(total_allocated),
        "breakdown": [
            {"label": "Utilized", "days": float(total_used)},
            {"label": "Pending Approval", "days": float(total_pending)},
            {"label": "Available", "days": float(total_avail)},
        ],
    }

    req_base = apply_employee_filters(
        LeaveRequest.objects.filter(start_date__gte=flt.start_date, start_date__lte=flt.end_date),
        tenant,
        flt,
        scope,
        prefix="employee",
    )
    approved_qs = req_base.filter(status=LeaveRequest.Status.APPROVED)

    # Report 16: Department-wise Leave Usage (Approved only)
    dept_usage = [
        {"department": r["employee__department__name"] or "Unassigned", "days": float(r["days"] or 0)}
        for r in approved_qs.values("employee__department__name").annotate(days=Sum("total_days")).order_by("-days")
    ]

    # Report 17: Monthly Leave Trend (Approved vs Requested)
    app_map = {}
    for row in approved_qs.annotate(m=TruncMonth("start_date")).values("m").annotate(days=Sum("total_days")):
        if row["m"]:
            app_map[row["m"].strftime("%Y-%m")] = float(row["days"] or 0)

    req_map = {}
    for row in (
        req_base.exclude(status__in=[LeaveRequest.Status.REJECTED, LeaveRequest.Status.CANCELLED])
        .annotate(m=TruncMonth("start_date"))
        .values("m")
        .annotate(days=Sum("total_days"))
    ):
        if row["m"]:
            req_map[row["m"].strftime("%Y-%m")] = float(row["days"] or 0)

    monthly_trend = [
        {
            "month": m_lbl,
            "approved_days": app_map.get(m_lbl, 0.0),
            "requested_days": req_map.get(m_lbl, 0.0),
        }
        for _, _, m_lbl in _month_iter(flt.start_date, flt.end_date)
    ]

    # Report 19: Leave Type Distribution (Approved only)
    type_dist = [
        {"leave_type": r["leave_type__name"], "code": r["leave_type__code"], "days": float(r["days"] or 0)}
        for r in approved_qs.values("leave_type__name", "leave_type__code").annotate(days=Sum("total_days")).order_by("-days")
    ]

    # Report 18: Paginated Leave Balance Summary
    total_bal = bal_qs.count()
    offset = max(0, (page - 1) * page_size)
    bal_rows = []
    for b in bal_qs.order_by("employee__employee_code", "leave_type__name")[offset : offset + page_size]:
        entitled = b.allocated + b.carried_forward
        bal_rows.append(
            {
                "employee_id": b.employee.employee_code,
                "employee_name": b.employee.full_name,
                "department": b.employee.department.name if b.employee.department else "Unassigned",
                "leave_type": b.leave_type.name,
                "entitled": float(entitled),
                "used": float(b.used),
                "available": float(b.available),
            }
        )

    return {
        "available": True,
        "leave_utilization": leave_utilization,
        "department_leave_usage": dept_usage,
        "monthly_leave_trend": monthly_trend,
        "leave_type_distribution": type_dist,
        "balance_summary": {
            "results": bal_rows,
            "total": total_bal,
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, (total_bal + page_size - 1) // page_size),
        },
    }
