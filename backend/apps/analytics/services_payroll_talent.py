from collections import defaultdict
from decimal import Decimal

from django.core.exceptions import PermissionDenied
from django.db.models import Avg, Count, Q, Sum
from django.db.models.functions import TruncMonth

from apps.analytics.filters import AnalyticsAccessScope, AnalyticsFilters, apply_employee_filters
from apps.analytics.services_overview import FINALIZED_PAYROLL_STATUSES, _month_iter, _year_month_pairs
from apps.enablement.models import EmployeeTraining
from apps.employees.models import Employee
from apps.operations.models import CandidateApplication, PerformanceReview
from apps.payroll.models import PayrollRun, Payslip
from apps.subscriptions.services import SubscriptionService


def get_payroll_data(tenant, user, flt: AnalyticsFilters, scope: AnalyticsAccessScope) -> dict:
    if not SubscriptionService.is_module_enabled(tenant, "PAYROLL"):
        return {"available": False, "reason": "Payroll module is not enabled in your subscription plan."}
    if not scope.can_view_payroll:
        raise PermissionDenied("Payroll analytics requires the 'view_payroll' permission.")

    ym_pairs = _year_month_pairs(flt.start_date, flt.end_date)
    ym_q = Q()
    for y, m in ym_pairs:
        ym_q |= Q(year=y, month=m)

    runs = list(
        PayrollRun.objects.filter(tenant=tenant, status__in=FINALIZED_PAYROLL_STATUSES)
        .filter(ym_q)
        .order_by("year", "month")
    )
    run_ids = [r.id for r in runs]
    payslips = apply_employee_filters(
        Payslip.objects.select_related("payroll_run", "employee", "employee__department").filter(payroll_run_id__in=run_ids),
        tenant,
        flt,
        scope,
        prefix="employee",
    )

    # Monthly Gross vs Net (R20) + Expense Trend (R23) + Deductions Stacked (R24)
    month_bucket = defaultdict(
        lambda: {
            "gross": Decimal("0.00"),
            "net": Decimal("0.00"),
            "employer_contrib": Decimal("0.00"),
            "pf": Decimal("0.00"),
            "esi": Decimal("0.00"),
            "pt": Decimal("0.00"),
            "tds": Decimal("0.00"),
            "other_deductions": Decimal("0.00"),
        }
    )
    dept_bucket = defaultdict(
        lambda: {"gross": Decimal("0.00"), "net": Decimal("0.00"), "employer_cost": Decimal("0.00")}
    )
    earnings_totals = defaultdict(Decimal)
    deductions_totals = defaultdict(Decimal)

    for ps in payslips:
        m_key = f"{ps.payroll_run.year}-{ps.payroll_run.month:02d}"
        er_contrib = (
            ps.pf_employer + ps.esi_employer + ps.lwf_employer + ps.gratuity_accrual + ps.bonus_accrual
        )
        other_ded = ps.lwf_employee + ps.loan_recovery

        mb = month_bucket[m_key]
        mb["gross"] += ps.gross_earnings
        mb["net"] += ps.net_pay
        mb["employer_contrib"] += er_contrib
        mb["pf"] += ps.pf_employee
        mb["esi"] += ps.esi_employee
        mb["pt"] += ps.professional_tax
        mb["tds"] += ps.tds
        mb["other_deductions"] += other_ded

        dept_name = ps.employee.department.name if ps.employee.department else "Unassigned"
        db = dept_bucket[dept_name]
        db["gross"] += ps.gross_earnings
        db["net"] += ps.net_pay
        db["employer_cost"] += ps.gross_earnings + er_contrib

        for comp_name, val in (ps.earnings_breakdown or {}).items():
            earnings_totals[comp_name] += Decimal(str(val or "0"))
        for comp_name, val in (ps.deductions_breakdown or {}).items():
            deductions_totals[comp_name] += Decimal(str(val or "0"))

    ordered_months = sorted(month_bucket.keys())
    monthly_gross_vs_net = [
        {"period": m, "gross": float(month_bucket[m]["gross"]), "net": float(month_bucket[m]["net"])}
        for m in ordered_months
    ]
    monthly_expense_trend = [
        {
            "period": m,
            "gross": float(month_bucket[m]["gross"]),
            "employer_contributions": float(month_bucket[m]["employer_contrib"]),
            "total_expense": float(month_bucket[m]["gross"] + month_bucket[m]["employer_contrib"]),
        }
        for m in ordered_months
    ]
    deductions_breakdown = [
        {
            "period": m,
            "pf": float(month_bucket[m]["pf"]),
            "esi": float(month_bucket[m]["esi"]),
            "professional_tax": float(month_bucket[m]["pt"]),
            "tds": float(month_bucket[m]["tds"]),
            "other_deductions": float(month_bucket[m]["other_deductions"]),
        }
        for m in ordered_months
    ]
    department_payroll_cost = [
        {
            "department": dept,
            "gross": float(vals["gross"]),
            "net": float(vals["net"]),
            "employer_cost": float(vals["employer_cost"]),
        }
        for dept, vals in sorted(dept_bucket.items(), key=lambda x: x[1]["employer_cost"], reverse=True)
    ]
    component_breakdown = {
        "earnings": [
            {"component": k, "type": "Earning", "amount": float(v)}
            for k, v in sorted(earnings_totals.items(), key=lambda x: x[1], reverse=True)
            if v > 0
        ],
        "deductions": [
            {"component": k, "type": "Deduction", "amount": float(v)}
            for k, v in sorted(deductions_totals.items(), key=lambda x: x[1], reverse=True)
            if v > 0
        ],
    }

    return {
        "available": True,
        "finalized_runs_count": len(runs),
        "monthly_gross_vs_net": monthly_gross_vs_net,
        "department_payroll_cost": department_payroll_cost,
        "component_breakdown": component_breakdown,
        "monthly_expense_trend": monthly_expense_trend,
        "deductions_breakdown": deductions_breakdown,
        "overtime_payment": {
            "available": False,
            "reason": "Overtime payment calculation is not configured in Payroll.",
            "data": [],
        },
    }


def get_recruitment_data(tenant, user, flt: AnalyticsFilters, scope: AnalyticsAccessScope) -> dict:
    if not SubscriptionService.is_module_enabled(tenant, "RECRUITMENT"):
        return {"available": False, "reason": "Recruitment module is not enabled in your subscription plan."}
    if not (scope.can_view_recruitment or scope.can_view_employees or scope.level == "company"):
        raise PermissionDenied("Recruitment analytics requires recruitment or HR access.")

    cands = CandidateApplication.objects.select_related(
        "job_posting", "job_posting__department", "converted_employee"
    ).filter(tenant=tenant)

    if scope.level == "department" and scope.department_ids:
        cands = cands.filter(job_posting__department_id__in=scope.department_ids)
    if flt.department_id is not None:
        cands = cands.filter(job_posting__department_id=flt.department_id)
    if flt.branch_id is not None:
        cands = cands.filter(Q(converted_employee__branch_id=flt.branch_id) | Q(converted_employee__isnull=True))
    if flt.employment_type:
        cands = cands.filter(job_posting__employment_type=flt.employment_type)

    period_cands = cands.filter(created_at__date__gte=flt.start_date, created_at__date__lte=flt.end_date)

    # Report 26: Current Pipeline Distribution (non-overlapping canonical stages)
    stage_order = [
        "Applied",
        "Screening",
        "Interview",
        "Offered",
        "Offer Accepted",
        "Offer On Hold",
        "Offer Withdrawn",
        "Offer Rejected",
        "Offer Declined",
        "Hired",
        "Joined",
        "No Show",
        "Rejected",
    ]
    stage_counts = {
        row["stage"]: row["count"]
        for row in period_cands.values("stage").annotate(count=Count("id"))
    }
    funnel = [{"stage": st, "count": stage_counts[st]} for st in stage_order if stage_counts.get(st, 0) > 0]
    for st, cnt in stage_counts.items():
        if st not in stage_order and cnt > 0:
            funnel.append({"stage": st, "count": cnt})

    # Report 27 & 28: Hires by Employee Joining Date (for converted hires + Joined stage)
    hires_qs = cands.filter(
        converted_employee__isnull=False,
        converted_employee__date_of_joining__gte=flt.start_date,
        converted_employee__date_of_joining__lte=flt.end_date,
    )
    hire_month_map = {}
    for row in hires_qs.annotate(m=TruncMonth("converted_employee__date_of_joining")).values("m").annotate(cnt=Count("id")):
        if row["m"]:
            hire_month_map[row["m"].strftime("%Y-%m")] = row["cnt"]
    monthly_hiring_trend = [
        {"month": m_lbl, "hires": hire_month_map.get(m_lbl, 0)}
        for _, _, m_lbl in _month_iter(flt.start_date, flt.end_date)
    ]

    dept_hiring = [
        {"department": r["job_posting__department__name"] or "Unassigned", "hires": r["cnt"]}
        for r in hires_qs.values("job_posting__department__name").annotate(cnt=Count("id")).order_by("-cnt")
    ]

    # Report 30: Average Time to Hire (calendar days from application created_at to joining date)
    tth_days = []
    for c in hires_qs:
        app_d = c.created_at.date()
        join_d = c.converted_employee.date_of_joining
        if app_d and join_d and join_d >= app_d:
            tth_days.append((join_d - app_d).days)
    avg_tth = round(sum(tth_days) / len(tth_days), 1) if tth_days else None

    return {
        "available": True,
        "pipeline_note": "Current pipeline stage snapshot for applications received in the selected period (historical transition log not stored).",
        "recruitment_funnel": funnel,
        "monthly_hiring_trend": monthly_hiring_trend,
        "department_hiring": dept_hiring,
        "candidate_source": {
            "available": False,
            "reason": "Candidate source tracking (e.g. Referral / Job Board) is not configured on CandidateApplication.",
            "data": [],
        },
        "average_time_to_hire": {
            "days": avg_tth,
            "sample_size": len(tth_days),
            "unit": "calendar days",
            "definition": "Employee date_of_joining minus Candidate application date",
        },
    }


def get_performance_data(tenant, user, flt: AnalyticsFilters, scope: AnalyticsAccessScope) -> dict:
    perf_enabled = SubscriptionService.is_module_enabled(tenant, "PERFORMANCE")
    lms_enabled = SubscriptionService.is_module_enabled(tenant, "LEARNING")

    if not perf_enabled and not lms_enabled:
        return {
            "available": False,
            "reason": "Neither Performance nor Learning modules are enabled in your subscription plan.",
        }

    perf_section = {"available": perf_enabled}
    if perf_enabled:
        reviews = apply_employee_filters(
            PerformanceReview.objects.select_related("cycle", "employee", "employee__department").filter(
                cycle__end_date__gte=flt.start_date,
                cycle__start_date__lte=flt.end_date,
            ),
            tenant,
            flt,
            scope,
            prefix="employee",
        )
        rating_buckets = {"4.5 – 5.0": 0, "3.5 – 4.4": 0, "2.5 – 3.4": 0, "Below 2.5": 0}
        used_self_fallback = 0
        completed_cnt = pending_cnt = overdue_cnt = 0

        for r in reviews:
            if r.status == PerformanceReview.Status.COMPLETED:
                completed_cnt += 1
            elif r.cycle.end_date < flt.today:
                overdue_cnt += 1
            else:
                pending_cnt += 1

            score = r.manager_rating if r.manager_rating is not None else r.self_rating
            if r.manager_rating is None and r.self_rating is not None:
                used_self_fallback += 1
            if score is None:
                continue
            val = float(score)
            if val >= 4.5:
                rating_buckets["4.5 – 5.0"] += 1
            elif val >= 3.5:
                rating_buckets["3.5 – 4.4"] += 1
            elif val >= 2.5:
                rating_buckets["2.5 – 3.4"] += 1
            else:
                rating_buckets["Below 2.5"] += 1

        dept_perf = [
            {
                "department": row["employee__department__name"] or "Unassigned",
                "avg_rating": round(float(row["avg_r"] or 0), 2),
                "review_count": row["cnt"],
            }
            for row in reviews.filter(manager_rating__isnull=False)
            .values("employee__department__name")
            .annotate(avg_r=Avg("manager_rating"), cnt=Count("id"))
            .order_by("-avg_r")
        ]

        perf_section.update(
            {
                "rating_distribution": [{"bracket": k, "count": v} for k, v in rating_buckets.items()],
                "used_self_fallback_count": used_self_fallback,
                "department_performance": dept_perf,
                "appraisal_completion": [
                    {"status": "Completed", "count": completed_cnt},
                    {"status": "Pending", "count": pending_cnt},
                    {"status": "Overdue", "count": overdue_cnt},
                ],
            }
        )

    lms_section = {"available": lms_enabled}
    if lms_enabled:
        enrollments = apply_employee_filters(
            EmployeeTraining.objects.select_related("course", "employee").filter(
                enrolled_at__gte=flt.start_date,
                enrolled_at__lte=flt.end_date,
            ),
            tenant,
            flt,
            scope,
            prefix="employee",
        )
        comp = in_prog = overdue = dropped = 0
        for e in enrollments:
            if e.status == "Completed":
                comp += 1
            elif e.status == "Dropped":
                dropped += 1
            elif e.due_date and e.due_date < flt.today:
                overdue += 1
            else:
                in_prog += 1
        lms_section["training_completion"] = [
            {"status": "Completed", "count": comp},
            {"status": "In Progress / Enrolled", "count": in_prog},
            {"status": "Overdue", "count": overdue},
            {"status": "Dropped", "count": dropped},
        ]
        lms_section["total_enrollments"] = comp + in_prog + overdue + dropped

    return {
        "available": True,
        "performance": perf_section,
        "training": lms_section,
    }
