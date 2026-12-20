from datetime import date, timedelta
from decimal import Decimal
import pytest
from django.db import connection, transaction
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.employees.models import Department, Designation, Employee, EmployeeDocument
from apps.enterprise.tasks import run_hr_daily_reminders_task
from apps.notifications.models import Notification
from apps.payroll.models import EmployeeCompensation
from apps.permissions.models import Role
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import SubscriptionPlan
from apps.tenants.services import TenantRegistrationService
from common.tenant_context import tenant_context


@pytest.fixture
def phase9_setup(db):
    seed_rbac_defaults()
    plan = SubscriptionPlan.objects.create(
        plan_name="Enterprise P9",
        plan_code="ENT_P9",
        monthly_price_per_employee=Decimal("175.00"),
        annual_price_per_employee=Decimal("150.00"),
        minimum_employee_count=10,
        maximum_employee_count=5000,
        enabled_modules=["CORE_HR", "ATTENDANCE", "LEAVE", "PAYROLL", "RECRUITMENT", "EXPENSES"],
    )
    sa = User.objects.create_superuser(email="sa_p9@r2shrms.com", password="Password123!", first_name="SA")
    res_a = TenantRegistrationService.register_customer(
        company_data={"company_name": "Alpha P9", "company_email": "a@p9.com"},
        admin_data={"first_name": "Alice", "email": "alice_p9@alpha.com", "password": "Password123!"},
        plan_id=plan.id,
        employee_limit=50,
        activate_immediately=True,
        performed_by=sa,
    )
    res_b = TenantRegistrationService.register_customer(
        company_data={"company_name": "Beta P9", "company_email": "b@p9.com"},
        admin_data={"first_name": "Bob", "email": "bob_p9@beta.com", "password": "Password123!"},
        plan_id=plan.id,
        employee_limit=50,
        activate_immediately=True,
        performed_by=sa,
    )
    return {"tenant_a": res_a["tenant"], "tenant_b": res_b["tenant"]}


def _auth(email, password):
    c = APIClient()
    r = c.post("/api/v1/auth/login/", {"email": email, "password": password}, format="json")
    assert r.status_code == 200
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")
    return c


@pytest.mark.django_db
def test_phase9_multilevel_workflow_routing_step_decision_and_rls(phase9_setup):
    tenant_a = phase9_setup["tenant_a"]
    tenant_b = phase9_setup["tenant_b"]
    client_a = _auth("alice_p9@alpha.com", "Password123!")
    client_b = _auth("bob_p9@beta.com", "Password123!")

    # Create Reporting Manager, Finance User, and Payroll Admin
    mgr_role = Role.objects.get(tenant=None, code="REPORTING_MANAGER")
    fin_role = Role.objects.get(tenant=None, code="FINANCE_USER")
    pay_role = Role.objects.get(tenant=None, code="PAYROLL_ADMIN")

    for email, role_id in [
        ("mgr@alpha.com", mgr_role.id),
        ("fin@alpha.com", fin_role.id),
        ("pay@alpha.com", pay_role.id),
    ]:
        res = client_a.post(
            "/api/v1/company/users/",
            {"first_name": email.split("@")[0], "email": email, "role_id": role_id, "password": "Password123!"},
            format="json",
        )
        assert res.status_code == 201

    mgr_client = _auth("mgr@alpha.com", "Password123!")
    fin_client = _auth("fin@alpha.com", "Password123!")
    pay_client = _auth("pay@alpha.com", "Password123!")

    # Configure 2-step Expense Workflow (>= 1000 INR)
    wf_res = client_a.post(
        "/api/v1/company/ops/workflows/",
        {
            "name": "High Value Expense Flow",
            "module": "Expense",
            "min_amount": "1000.00",
            "steps": [
                {"step_order": 1, "approver_role_code": "REPORTING_MANAGER", "approver_label": "Manager"},
                {"step_order": 2, "approver_role_code": "FINANCE_USER", "approver_label": "Finance"},
            ],
        },
        format="json",
    )
    assert wf_res.status_code == 201
    wf_id = wf_res.data["data"]["id"]

    # Initiate Approval Request
    app_res = client_a.post(
        "/api/v1/company/ops/workflow-approvals/",
        {"module": "Expense", "record_reference": "EXP-901", "amount": "2500.00", "summary": "Client travel"},
        format="json",
    )
    assert app_res.status_code == 201
    app_id = app_res.data["data"]["id"]
    assert app_res.data["data"]["total_steps"] == 2

    # Cannot delete workflow while approval exists
    assert client_a.delete(f"/api/v1/company/ops/workflows/{wf_id}/").status_code == 400

    # Wrong role cannot decide step 1
    assert pay_client.post(f"/api/v1/company/ops/workflow-approvals/{app_id}/decide/", {"approve": True}, format="json").status_code == 403

    # Step 1: Manager approves -> advances to step 2
    s1 = mgr_client.post(f"/api/v1/company/ops/workflow-approvals/{app_id}/decide/", {"approve": True}, format="json")
    assert s1.status_code == 200
    assert s1.data["data"]["status"] == "Pending"
    assert s1.data["data"]["current_step"] == 2

    # Step 2: Finance approves -> Approved
    s2 = fin_client.post(f"/api/v1/company/ops/workflow-approvals/{app_id}/decide/", {"approve": True}, format="json")
    assert s2.status_code == 200
    assert s2.data["data"]["status"] == "Approved"
    assert len(s2.data["data"]["step_history"]) == 2

    # Cross-Tenant API & PostgreSQL RLS isolation
    assert len(client_b.get("/api/v1/company/ops/workflows/").data["results"]) == 0
    assert len(client_b.get("/api/v1/company/ops/workflow-approvals/").data["results"]) == 0
    if connection.vendor == "postgresql":
        with transaction.atomic():
            with connection.cursor() as cur:
                cur.execute(
                    """
                    DO $$
                    BEGIN
                        IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'r2s_rls_verifier') THEN
                            CREATE ROLE r2s_rls_verifier NOLOGIN;
                        END IF;
                    END$$;
                    """
                )
                cur.execute("GRANT SELECT ON ops_workflows, ops_workflow_steps, ops_workflow_approvals TO r2s_rls_verifier;")
                cur.execute("SET LOCAL ROLE r2s_rls_verifier;")
                cur.execute("SELECT set_config('app.bypass_rls', 'off', true);")
                cur.execute("SELECT set_config('app.current_tenant_id', %s, true);", [str(tenant_b.id)])
                cur.execute("SELECT COUNT(*) FROM ops_workflows;")
                assert cur.fetchone()[0] == 0
                cur.execute("SELECT COUNT(*) FROM ops_workflow_approvals;")
                assert cur.fetchone()[0] == 0
                cur.execute("RESET ROLE;")


@pytest.mark.django_db
def test_phase9_candidate_conversion_csv_exports_and_daily_reminders(phase9_setup):
    tenant_a = phase9_setup["tenant_a"]
    tenant_b = phase9_setup["tenant_b"]
    client_a = _auth("alice_p9@alpha.com", "Password123!")

    with tenant_context(tenant_a.id):
        dept = Department.objects.create(tenant=tenant_a, name="Engineering", code="DEP_0001")
        desig = Designation.objects.create(tenant=tenant_a, title="Senior Engineer", code="DES_0001")

    # 1. Job -> Candidate -> Interview -> Convert to Employee
    job_id = client_a.post(
        "/api/v1/company/ops/jobs/",
        {"title": "Senior Engineer", "code": "JOB-901", "department": dept.id, "designation": desig.id},
        format="json",
    ).data["id"]

    cand_id = client_a.post(
        "/api/v1/company/ops/candidates/",
        {"job_posting": job_id, "full_name": "Kavya Nair", "email": "kavya@alpha.com", "phone": "+91 9876543210"},
        format="json",
    ).data["id"]

    sch = client_a.post(
        f"/api/v1/company/ops/candidates/{cand_id}/schedule-interview/",
        {"interview_date": "2026-12-22T11:00:00Z", "interview_panel": "Alice + Tech Lead", "interview_mode": "Video"},
        format="json",
    )
    assert sch.status_code == 200
    assert sch.data["data"]["stage"] == "Interview"

    conv = client_a.post(
        f"/api/v1/company/ops/candidates/{cand_id}/convert-to-employee/",
        {"employee_code": "EMP-9001"},
        format="json",
    )
    assert conv.status_code == 201
    emp_id = conv.data["employee_id"]
    assert conv.data["data"]["stage"] == "Hired"
    # Second conversion must fail
    assert client_a.post(f"/api/v1/company/ops/candidates/{cand_id}/convert-to-employee/", {}, format="json").status_code == 400

    # 2. CSV Exports (Payroll Salary Register, Attendance Logs, Leave Requests)
    with tenant_context(tenant_a.id):
        Employee.objects.filter(pk=emp_id).update(employment_status="Active")
        EmployeeCompensation.objects.create(
            tenant=tenant_a, employee_id=emp_id, ctc_annual=Decimal("600000.00"),
            basic_monthly=Decimal("30000.00"), effective_from=date(2026, 4, 1),
        )
    run_id = client_a.post("/api/v1/company/payroll/runs/process/", {"month": 12, "year": 2026}, format="json").data["data"]["id"]

    pay_csv = client_a.get(f"/api/v1/company/payroll/runs/{run_id}/export-csv/")
    assert pay_csv.status_code == 200
    assert "text/csv" in pay_csv["Content-Type"]
    assert "EMP-9001" in pay_csv.content.decode("utf-8-sig")

    att_csv = client_a.get("/api/v1/company/time/logs/export-csv/")
    assert att_csv.status_code == 200
    assert "Employee Code" in att_csv.content.decode("utf-8-sig")

    lv_csv = client_a.get("/api/v1/company/leaves/requests/export-csv/")
    assert lv_csv.status_code == 200
    assert "Leave Type" in lv_csv.content.decode("utf-8-sig")

    # 3. Daily HR Reminders Celery Task (Birthday, Anniversary, Probation, Doc Expiry)
    today = timezone.now().date()
    with tenant_context(tenant_a.id):
        Employee.objects.filter(pk=emp_id).update(
            date_of_birth=today.replace(year=1994),
            date_of_joining=today.replace(year=today.year - 2),
            employment_status="Probation",
            probation_end_date=today + timedelta(days=3),
        )
        EmployeeDocument.objects.create(
            tenant=tenant_a, employee_id=emp_id, title="Passport", category="Identity",
            expiry_date=today + timedelta(days=5),
        )

    task_res = run_hr_daily_reminders_task(tenant_id=tenant_a.id)
    assert task_res["alerts_created"] >= 4
    cats = set(Notification.objects.filter(tenant=tenant_a).values_list("category", flat=True))
    assert {"Birthday", "Anniversary", "Probation", "Document"}.issubset(cats)
    assert Notification.objects.filter(tenant=tenant_b).count() == 0
