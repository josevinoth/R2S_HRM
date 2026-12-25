from datetime import date, datetime, time as dt_time, timedelta
from decimal import Decimal
from io import BytesIO
import openpyxl
import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import TenantMembership, User
from apps.attendance.models import AttendanceLog, AttendanceRegularization, Holiday, Shift
from apps.employees.models import Department, Employee
from apps.enablement.models import EmployeeTraining, TrainingCourse
from apps.leaves.models import LeaveBalance, LeaveRequest, LeaveType
from apps.operations.models import AppraisalCycle, CandidateApplication, JobPosting, PerformanceReview
from apps.payroll.models import EmployeeCompensation, PayrollRun
from apps.payroll.services import PayrollService
from apps.permissions.models import Role, UserRole
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import SubscriptionPlan
from apps.tenants.models import Branch
from apps.tenants.services import TenantRegistrationService
from common.tenant_context import tenant_context


@pytest.fixture
def bi_tenants(db):
    seed_rbac_defaults()
    plan = SubscriptionPlan.objects.create(
        plan_name="BI Suite",
        plan_code="BI_ENT",
        monthly_price_per_employee=Decimal("100.00"),
        annual_price_per_employee=Decimal("80.00"),
        minimum_employee_count=1,
        maximum_employee_count=5000,
        enabled_modules=[
            "CORE_HR", "ATTENDANCE", "LEAVE", "PAYROLL",
            "RECRUITMENT", "PERFORMANCE", "LEARNING", "REPORTS",
        ],
    )
    sa = User.objects.create_superuser(email="sa_bi@r2shrms.com", password="Password123!", first_name="SA")
    res_a = TenantRegistrationService.register_customer(
        company_data={"company_name": "Alpha BI Corp", "company_email": "hr@alphabi.example", "timezone": "Asia/Kolkata"},
        admin_data={"first_name": "Ananya", "email": "ananya@alphabi.example", "password": "Password123!"},
        plan_id=plan.id,
        employee_limit=200,
        activate_immediately=True,
        performed_by=sa,
    )
    res_b = TenantRegistrationService.register_customer(
        company_data={"company_name": "Beta Secrets Corp", "company_email": "hr@betabi.example"},
        admin_data={"first_name": "Bharat", "email": "bharat@betabi.example", "password": "Password123!"},
        plan_id=plan.id,
        employee_limit=200,
        activate_immediately=True,
        performed_by=sa,
    )
    return {"tenant_a": res_a["tenant"], "admin_a": res_a["admin_user"], "tenant_b": res_b["tenant"]}


def _login(email, password="Password123!"):
    client = APIClient()
    res = client.post("/api/v1/auth/login/", {"email": email, "password": password}, format="json")
    assert res.status_code == 200
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
    return client


@pytest.mark.django_db
def test_hr_analytics_bi_calculations_permissions_exports_and_isolation(bi_tenants):
    t_a = bi_tenants["tenant_a"]
    t_b = bi_tenants["tenant_b"]
    admin_a = bi_tenants["admin_a"]
    today = timezone.localdate()
    first_of_month = today.replace(day=1)

    with tenant_context(t_a.id):
        dept_eng = Department.objects.create(tenant=t_a, name="Engineering", code="DEP_0001")
        dept_hr = Department.objects.create(tenant=t_a, name="People Ops", code="DEP_0002")
        branch_blr = Branch.objects.create(tenant=t_a, name="Bengaluru", code="BLR")

        # 1 Active with DOB & DOJ in prior year, 1 Probation joined this month (missing DOB), 1 Exited this month
        e1 = Employee.objects.create(
            tenant=t_a, employee_code="BI-001", first_name="Asha", last_name="Patel",
            email="asha@alphabi.example", gender="Female", date_of_birth=date(1994, 5, 10),
            branch=branch_blr, department=dept_eng, employment_type="Full-Time",
            employment_status="Active", date_of_joining=first_of_month - timedelta(days=400),
        )
        e2 = Employee.objects.create(
            tenant=t_a, employee_code="BI-002", first_name="Rohan", last_name="Kumar",
            email="rohan@alphabi.example", gender="", branch=branch_blr, department=dept_hr,
            employment_type="Contract", employment_status="Probation", date_of_joining=first_of_month,
        )
        e3 = Employee.objects.create(
            tenant=t_a, employee_code="BI-003", first_name="Vikram", last_name="Singh",
            email="vikram@alphabi.example", gender="Male", branch=branch_blr, department=dept_eng,
            employment_type="Full-Time", employment_status="Terminated",
            date_of_joining=first_of_month - timedelta(days=200), exit_date=today,
        )

        # HR Executive user (lacks view_payroll permission!) + HR Admin (has ALL modules) + Regular Employee
        hr_user = User.objects.create_user(
            email="hrexec@alphabi.example", password="Password123!", first_name="HRExec",
            is_active=True, email_verified=True, status=User.Status.ACTIVE,
        )
        TenantMembership.objects.create(user=hr_user, tenant=t_a, is_default=True, is_active=True)
        UserRole.objects.create(tenant=t_a, user=hr_user, role=Role.objects.get(tenant=None, code="HR_EXECUTIVE"))

        hr_full_user = User.objects.create_user(
            email="hradmin_full@alphabi.example", password="Password123!", first_name="HRAdmin",
            is_active=True, email_verified=True, status=User.Status.ACTIVE,
        )
        TenantMembership.objects.create(user=hr_full_user, tenant=t_a, is_default=True, is_active=True)
        UserRole.objects.create(tenant=t_a, user=hr_full_user, role=Role.objects.get(tenant=None, code="HR_ADMIN"))

        emp_user = User.objects.create_user(
            email="asha@alphabi.example", password="Password123!", first_name="Asha",
            is_active=True, email_verified=True, status=User.Status.ACTIVE,
        )
        TenantMembership.objects.create(user=emp_user, tenant=t_a, is_default=True, is_active=True)
        UserRole.objects.create(tenant=t_a, user=emp_user, role=Role.objects.get(tenant=None, code="EMPLOYEE"))
        e1.user = emp_user
        e1.save(update_fields=["user"])

        # Shift with Saturday/Sunday weekly off + Attendance logs & exception
        shift = Shift.objects.create(
            tenant=t_a, name="Day Shift", code="DAY",
            start_time=dt_time(9, 30), end_time=dt_time(18, 30),
            grace_minutes=15, weekly_off_days=["Saturday", "Sunday"], is_default=True,
        )
        AttendanceLog.objects.create(
            tenant=t_a, employee=e1, attendance_date=today, shift=shift,
            check_in=timezone.make_aware(datetime.combine(today, dt_time(10, 0))),
            status=AttendanceLog.Status.LATE, is_late=True, late_minutes=30, work_hours=Decimal("8.00"),
        )
        if today > first_of_month:
            AttendanceLog.objects.create(
                tenant=t_a, employee=e1, attendance_date=first_of_month, shift=shift,
                check_in=timezone.make_aware(datetime.combine(first_of_month, dt_time(9, 30))),
                check_out=None, status=AttendanceLog.Status.PRESENT,
            )
        AttendanceRegularization.objects.create(
            tenant=t_a, employee=e2, attendance_date=today,
            requested_check_in=timezone.make_aware(datetime.combine(today, dt_time(9, 30))),
            requested_check_out=timezone.make_aware(datetime.combine(today, dt_time(18, 30))),
            reason="Biometric offline", status=AttendanceRegularization.Status.PENDING,
        )

        # Leaves (Approved + Rejected + Cancelled -> only Approved counts in usage)
        lt = LeaveType.objects.create(tenant=t_a, name="Casual Leave", code="CL", annual_quota=Decimal("12.00"))
        LeaveBalance.objects.create(tenant=t_a, employee=e1, leave_type=lt, year=today.year, allocated=Decimal("12.00"), used=Decimal("2.00"))
        LeaveRequest.objects.create(tenant=t_a, employee=e2, leave_type=lt, start_date=today, end_date=today, total_days=Decimal("1.00"), reason="Personal", status=LeaveRequest.Status.APPROVED)
        LeaveRequest.objects.create(tenant=t_a, employee=e1, leave_type=lt, start_date=today, end_date=today, total_days=Decimal("1.00"), reason="Denied", status=LeaveRequest.Status.REJECTED)
        LeaveRequest.objects.create(tenant=t_a, employee=e1, leave_type=lt, start_date=today, end_date=today, total_days=Decimal("1.00"), reason="Cancelled", status=LeaveRequest.Status.CANCELLED)

        # Payroll: Process & Approve THIS month, keep Draft for NEXT month (must be excluded!)
        PayrollService.seed_indian_statutory_defaults(t_a)
        EmployeeCompensation.objects.create(
            tenant=t_a, employee=e1, ctc_annual=Decimal("1200000.00"),
            basic_monthly=Decimal("50000.00"), hra_monthly=Decimal("20000.00"),
            special_allowance_monthly=Decimal("30000.00"), effective_from=date(today.year, 1, 1),
            work_state="Karnataka",
        )
        run = PayrollService.process_payroll(tenant=t_a, month=today.month, year=today.year, performed_by=admin_a)
        PayrollService.approve_payroll(tenant=t_a, run=run, approver=admin_a)
        next_m = 1 if today.month == 12 else today.month + 1
        next_y = today.year + 1 if today.month == 12 else today.year
        PayrollRun.objects.create(
            tenant=t_a, month=next_m, year=next_y, financial_year="2026-2027",
            pay_date=date(next_y, next_m, 28), status=PayrollRun.Status.DRAFT,
            total_gross=Decimal("999999.00"), total_net_pay=Decimal("888888.00"),
        )

        # Recruitment + Performance + Training
        job = JobPosting.objects.create(tenant=t_a, title="Backend Dev", code="JO_10001", department=dept_eng)
        cand1 = CandidateApplication.objects.create(
            tenant=t_a, job_posting=job, full_name="Neha", email="neha@c.example",
            stage=CandidateApplication.Stage.OFFER_ACCEPTED,
        )
        CandidateApplication.objects.create(
            tenant=t_a, job_posting=job, full_name="Asha Hire", email="asha@alphabi.example",
            stage=CandidateApplication.Stage.JOINED, converted_employee=e2,
        )
        cyc = AppraisalCycle.objects.create(
            tenant=t_a, name="FY26", financial_year="2026-2027",
            start_date=date(today.year, 1, 1), end_date=today + timedelta(days=30),
        )
        PerformanceReview.objects.create(
            tenant=t_a, cycle=cyc, employee=e1, manager_rating=Decimal("4.6"),
            status=PerformanceReview.Status.COMPLETED,
        )
        course = TrainingCourse.objects.create(tenant=t_a, code="SEC-1", title="Security")
        EmployeeTraining.objects.create(tenant=t_a, course=course, employee=e1, status="Completed", progress_percent=100)

    # Tenant B secret department & employee
    with tenant_context(t_b.id):
        dept_b = Department.objects.create(tenant=t_b, name="TopSecretDept", code="DEP_B")
        Employee.objects.create(
            tenant=t_b, employee_code="BETA-1", first_name="Secret", last_name="Exec",
            email="sec@betabi.example", department=dept_b, employment_status="Active",
            date_of_joining=first_of_month,
        )

    client_a = _login("ananya@alphabi.example")
    client_hr = _login("hrexec@alphabi.example")
    client_hr_admin = _login("hradmin_full@alphabi.example")
    client_emp = _login("asha@alphabi.example")
    client_b = _login("bharat@betabi.example")

    # Overview KPIs + Payroll permission redaction
    ov_a = client_a.get("/api/v1/company/analytics/overview/?preset=this_month")
    assert ov_a.status_code == 200
    kpis_a = {k["key"]: k for k in ov_a.data["data"]["kpis"]}
    assert kpis_a["active_employees"]["value"] == 2  # Active + Probation (e3 exited today -> excluded)
    assert kpis_a["present_today"]["value"] == 1
    assert kpis_a["absent_today"]["value"] == 0  # missing log NOT counted as absent
    assert kpis_a["on_leave_today"]["value"] == 1  # Rejected/Cancelled excluded
    assert kpis_a["new_joiners"]["value"] == 1  # e2 joined first_of_month
    assert kpis_a["employees_exited"]["value"] == 1
    assert kpis_a["monthly_gross_payroll"]["value"] == float(run.total_gross)

    ov_hr = client_hr.get("/api/v1/company/analytics/overview/?preset=this_month")
    assert ov_hr.status_code == 200
    hr_kpis = {k["key"]: k for k in ov_hr.data["data"]["kpis"]}
    assert hr_kpis["monthly_gross_payroll"]["value"] is None
    assert hr_kpis["monthly_gross_payroll"]["formatted_value"] == "Restricted"
    assert client_hr.get("/api/v1/company/analytics/payroll/?preset=this_month").status_code == 403

    # Workforce reports (gender Unknown, missing DOB disclosed)
    wf_a = client_a.get("/api/v1/company/analytics/workforce/?preset=this_month")
    assert wf_a.status_code == 200
    assert wf_a.data["data"]["excluded_missing_dob"] == 1
    assert any(g["gender"] == "Unknown / Not Specified" for g in wf_a.data["data"]["gender_distribution"])

    # Filter by Department + Cross-tenant Department rejection
    wf_eng = client_a.get(f"/api/v1/company/analytics/workforce/?department={dept_eng.id}")
    assert wf_eng.status_code == 200
    assert wf_eng.data["data"]["total_active"] == 1
    assert client_a.get(f"/api/v1/company/analytics/workforce/?department={dept_b.id}").status_code == 403
    assert client_a.get("/api/v1/company/analytics/overview/?start_date=2026-12-10&end_date=2026-12-01").status_code == 400

    # Attendance (overtime honest unavailable + exceptions pagination)
    att_a = client_a.get("/api/v1/company/analytics/attendance/?preset=this_month&page=1&page_size=5")
    assert att_a.status_code == 200
    assert att_a.data["data"]["overtime_hours"]["available"] is False
    assert att_a.data["data"]["exceptions"]["total"] >= 2

    # Leave (Approved only usage)
    lv_a = client_a.get("/api/v1/company/analytics/leave/?preset=this_month")
    assert lv_a.status_code == 200
    assert lv_a.data["data"]["department_leave_usage"][0]["days"] == 1.0

    # Payroll (Finalized only, Draft ignored)
    pay_a = client_a.get("/api/v1/company/analytics/payroll/?preset=this_year")
    assert pay_a.status_code == 200
    assert pay_a.data["data"]["finalized_runs_count"] == 1
    assert pay_a.data["data"]["overtime_payment"]["available"] is False

    # Recruitment & Performance
    rec_a = client_a.get("/api/v1/company/analytics/recruitment/?preset=this_month")
    assert rec_a.status_code == 200
    assert rec_a.data["data"]["candidate_source"]["available"] is False
    perf_a = client_a.get("/api/v1/company/analytics/performance/?preset=this_month")
    assert perf_a.status_code == 200
    assert perf_a.data["data"]["training"]["training_completion"][0]["count"] == 1

    # Exports (CSV, XLSX, PDF) + tenant isolation check (Tenant B never sees Alpha BI data)
    csv_res = client_a.get("/api/v1/company/analytics/export/?section=workforce&file_format=csv&preset=this_month")
    assert csv_res.status_code == 200
    assert "Alpha BI Corp" in csv_res.content.decode("utf-8")
    assert "TopSecretDept" not in csv_res.content.decode("utf-8")

    xlsx_res = client_a.get("/api/v1/company/analytics/export/?section=payroll&file_format=xlsx&preset=this_year")
    assert xlsx_res.status_code == 200
    wb = openpyxl.load_workbook(BytesIO(xlsx_res.content))
    assert len(wb.sheetnames) >= 2

    pdf_res = client_a.get("/api/v1/company/analytics/export/?section=overview&file_format=pdf&preset=this_month")
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF-")

    # HR Admin has ALL modules including Payroll Analytics!
    assert client_hr_admin.get("/api/v1/company/analytics/payroll/?preset=this_year").status_code == 200
    assert client_hr_admin.get("/api/v1/company/hr/employees/").status_code == 200
    assert client_hr_admin.get("/api/v1/company/ops/jobs/").status_code == 200

    # HR Executive cannot export Payroll!
    assert client_hr.get("/api/v1/company/analytics/export/?section=payroll&file_format=csv").status_code == 403

    # Regular Employee (user level) is blocked from HR-Admin-only modules and scoped to self on shared APIs!
    assert client_emp.get("/api/v1/company/hr/employees/").status_code == 403
    assert client_emp.get("/api/v1/company/ops/jobs/").status_code == 403
    assert client_emp.get("/api/v1/company/payroll/runs/").status_code == 403
    assert client_emp.get("/api/v1/company/time/roster/").status_code == 403
    assert client_emp.get("/api/v1/company/leaves/balances/").status_code == 403
    # Employee cannot apply leave for another employee (e2)
    bad_lv = client_emp.post(
        "/api/v1/company/leaves/requests/",
        {"employee": e2.id, "leave_type": lt.id, "start_date": today.isoformat(), "end_date": today.isoformat(), "reason": "Spoof"},
        format="json",
    )
    assert bad_lv.status_code == 403

    # ESS Salary Structure & Team permissions
    ess_pay = client_emp.get("/api/v1/company/payroll/ess/")
    assert ess_pay.status_code == 200
    assert ess_pay.data["salary_structure"] is not None
    assert ess_pay.data["salary_structure"]["ctc_annual"] == "1200000.00"
    assert client_emp.get("/api/v1/company/hr/ess/team/").status_code == 403
    assert client_hr_admin.get("/api/v1/company/hr/ess/team/").status_code == 200

    # ESS My Timesheets: employee can open, log hours, submit own sheet, blocked from others/approval
    ts_create = client_emp.post(
        "/api/v1/company/time/timesheets/",
        {"week_start_date": first_of_month.isoformat()},
        format="json",
    )
    assert ts_create.status_code == 201
    ts_id = ts_create.data["data"]["id"]
    wk_start = ts_create.data["data"]["week_start_date"]
    ts_entry = client_emp.post(
        f"/api/v1/company/time/timesheets/{ts_id}/add-entry/",
        {"work_date": wk_start, "project_name": "Core API", "task_description": "Implemented ESS tests", "hours_worked": "8.00"},
        format="json",
    )
    assert ts_entry.status_code == 201
    ts_submit = client_emp.post(f"/api/v1/company/time/timesheets/{ts_id}/submit/", {}, format="json")
    assert ts_submit.status_code == 200
    assert ts_submit.data["data"]["status"] == "Submitted"
    assert client_emp.post(f"/api/v1/company/time/timesheets/{ts_id}/review/", {"approve": True}, format="json").status_code == 403
    assert client_emp.post("/api/v1/company/time/timesheets/", {"employee": e2.id}, format="json").status_code == 403

    # Tenant B isolation
    wf_b = client_b.get("/api/v1/company/analytics/workforce/?preset=this_month")
    assert wf_b.status_code == 200
    assert wf_b.data["data"]["total_active"] == 1
    assert [d["department"] for d in wf_b.data["data"]["headcount_by_department"]] == ["TopSecretDept"]
