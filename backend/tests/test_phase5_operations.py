from datetime import date
from decimal import Decimal
import pytest
from django.db import connection, transaction
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.employees.models import Employee
from apps.operations.models import ExpenseClaim, JobPosting, SupportTicket
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import SubscriptionPlan
from apps.tenants.services import TenantRegistrationService
from common.tenant_context import tenant_context


@pytest.fixture
def phase5_tenants(db):
    seed_rbac_defaults()
    plan = SubscriptionPlan.objects.create(
        plan_name="Enterprise",
        plan_code="ENT_P5",
        monthly_price_per_employee=Decimal("175.00"),
        annual_price_per_employee=Decimal("150.00"),
        minimum_employee_count=1,
        maximum_employee_count=5000,
        enabled_modules=["CORE_HR", "ATTENDANCE", "LEAVE", "PAYROLL", "RECRUITMENT", "PERFORMANCE", "EXPENSES", "REPORTS"],
    )
    sa = User.objects.create_superuser(email="sa_p5@r2shrms.com", password="Password123!", first_name="SA")
    res_a = TenantRegistrationService.register_customer(
        company_data={"company_name": "Alpha P5", "company_email": "a@p5.com"},
        admin_data={"first_name": "Alice", "email": "alice_p5@alpha.com", "password": "Password123!"},
        plan_id=plan.id,
        employee_limit=50,
        activate_immediately=True,
        performed_by=sa,
    )
    res_b = TenantRegistrationService.register_customer(
        company_data={"company_name": "Beta P5", "company_email": "b@p5.com"},
        admin_data={"first_name": "Bob", "email": "bob_p5@beta.com", "password": "Password123!"},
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
def test_phase5_recruitment_performance_expenses_analytics_and_support(phase5_tenants):
    client_a = _auth("alice_p5@alpha.com", "Password123!")
    sa_client = _auth("sa_p5@r2shrms.com", "Password123!")

    # 1. Recruitment ATS (including auto-generated JO_10000+id job code & directory interview panel)
    job = client_a.post(
        "/api/v1/company/ops/jobs/",
        {"title": "Backend Engineer", "code": "BE-01", "location": "Bengaluru"},
        format="json",
    )
    assert job.status_code == 201
    auto_job = client_a.post(
        "/api/v1/company/ops/jobs/",
        {
            "title": "Design Engineer",
            "location": "Chennai",
            "description": "3+ years CAD, SolidWorks & GD&T experience.",
        },
        format="json",
    )
    assert auto_job.status_code == 201
    assert auto_job.data["code"] == f"JO_{10000 + auto_job.data['id']}"
    assert "SolidWorks" in auto_job.data["description"]

    cand = client_a.post(
        "/api/v1/company/ops/candidates/",
        {
            "job_posting": job.data["id"],
            "full_name": "Ananya Iyer",
            "email": "ananya@example.com",
            "gender": "Female",
            "experience_years": "4.5",
        },
        format="json",
    )
    assert cand.status_code == 201
    assert cand.data["gender"] == "Female"
    assert [h["to_stage"] for h in cand.data["stage_history"]] == ["Applied"]
    assert cand.data["stage_history"][0]["changed_at"]

    sc = client_a.post(
        f"/api/v1/company/ops/candidates/{cand.data['id']}/move-stage/",
        {"stage": "Screening", "notes": "Resume shortlisted by HR"},
        format="json",
    )
    assert sc.status_code == 200
    assert [h["to_stage"] for h in sc.data["data"]["stage_history"]] == ["Applied", "Screening"]

    # Employee directory panelists from Tenant A work; foreign Tenant B employee ID is rejected (400)
    with tenant_context(phase5_tenants["tenant_b"].id):
        foreign_emp = Employee.objects.create(
            tenant=phase5_tenants["tenant_b"], employee_code="B-PANEL", first_name="Foreign", last_name="Lead", email="fp@beta.com"
        )
    panel_emp = client_a.post(
        "/api/v1/company/hr/employees/",
        {"employee_code": "A-PANEL", "first_name": "Vikram", "last_name": "Menon", "email": "vikram@alpha.com", "employment_status": "Active"},
        format="json",
    ).data["data"]
    bad_iv = client_a.post(
        f"/api/v1/company/ops/candidates/{cand.data['id']}/schedule-interview/",
        {"interview_date": "2026-12-22T10:00:00Z", "interview_panel_ids": [foreign_emp.id]},
        format="json",
    )
    assert bad_iv.status_code == 400
    ok_iv = client_a.post(
        f"/api/v1/company/ops/candidates/{cand.data['id']}/schedule-interview/",
        {"interview_date": "2026-12-22T10:00:00Z", "interview_panel_ids": [panel_emp["id"]]},
        format="json",
    )
    assert ok_iv.status_code == 200
    assert "Vikram Menon (A-PANEL)" in ok_iv.data["data"]["interview_panel"]
    mv = client_a.post(
        f"/api/v1/company/ops/candidates/{cand.data['id']}/move-stage/",
        {"stage": "Hired"},
        format="json",
    )
    assert mv.status_code == 200
    assert mv.data["data"]["stage"] == "Hired"
    stages_seq = [h["to_stage"] for h in mv.data["data"]["stage_history"]]
    assert stages_seq == ["Applied", "Screening", "Interview", "Hired"]
    assert all(bool(h["changed_at"]) for h in mv.data["data"]["stage_history"])
    assert "Vikram Menon" in mv.data["data"]["stage_history"][2]["notes"]

    # 2. Employee + Performance Goal + Expense Claim
    emp_res = client_a.post(
        "/api/v1/company/hr/employees/",
        {"employee_code": "E-501", "first_name": "Dev", "last_name": "Menon", "email": "dev@alpha.com", "employment_status": "Active"},
        format="json",
    )
    emp_id = emp_res.data["data"]["id"]

    cyc = client_a.post(
        "/api/v1/company/ops/cycles/",
        {"name": "FY26-27", "financial_year": "2026-2027", "start_date": "2026-04-01", "end_date": "2027-03-31"},
        format="json",
    )
    assert cyc.status_code == 201
    goal = client_a.post(
        "/api/v1/company/ops/goals/",
        {"cycle": cyc.data["id"], "employee": emp_id, "title": "Deliver Payroll", "weightage": "50.00"},
        format="json",
    )
    assert goal.status_code == 201

    exp = client_a.post(
        "/api/v1/company/ops/expenses/",
        {"employee": emp_id, "title": "Client Travel", "category": "Travel", "expense_date": "2026-12-15", "amount": "4500.00"},
        format="json",
    )
    assert exp.status_code == 201
    rev = client_a.post(
        f"/api/v1/company/ops/expenses/{exp.data['id']}/review/",
        {"decision": "Approved"},
        format="json",
    )
    assert rev.status_code == 200
    assert rev.data["data"]["status"] == "Approved"

    # 3. HR Analytics
    ana = client_a.get("/api/v1/company/ops/reports/analytics/")
    assert ana.status_code == 200
    assert len(ana.data["data"]["expense_by_category"]) == 1
    assert ana.data["data"]["recruitment_pipeline"][0]["stage"] == "Hired"

    # 4. Support Ticket: Company raises -> Super Admin resolves
    tkt = client_a.post(
        "/api/v1/company/ops/support/",
        {"subject": "Need SSO Setup", "category": "Technical", "priority": "High", "description": "Enable SAML"},
        format="json",
    )
    assert tkt.status_code == 201
    tkt_id = tkt.data["id"]

    sa_list = sa_client.get("/api/v1/saas/support/")
    assert sa_list.status_code == 200
    assert sa_list.data["count"] == 1

    res_tkt = sa_client.post(
        f"/api/v1/saas/support/{tkt_id}/resolve/",
        {"status": "Resolved", "resolution_notes": "Configured SAML metadata"},
        format="json",
    )
    assert res_tkt.status_code == 200
    assert res_tkt.data["data"]["status"] == "Resolved"


@pytest.mark.django_db
def test_phase5_cross_tenant_isolation_and_rls(phase5_tenants):
    tenant_a = phase5_tenants["tenant_a"]
    tenant_b = phase5_tenants["tenant_b"]

    with tenant_context(tenant_b.id):
        emp_b = Employee.objects.create(
            tenant=tenant_b, employee_code="B-501", first_name="Beta", last_name="Ops", email="bops@beta.com", employment_status="Active"
        )
        JobPosting.objects.create(tenant=tenant_b, title="Beta Job", code="BJ-1")
        ExpenseClaim.objects.create(
            tenant=tenant_b, employee=emp_b, title="Beta Flight", expense_date=date(2026, 12, 10), amount=Decimal("9000.00")
        )
        SupportTicket.objects.create(
            tenant=tenant_b, ticket_number="R2S-TKT-BETA1", subject="Beta Issue", description="Private"
        )

    client_a = _auth("alice_p5@alpha.com", "Password123!")
    assert client_a.get("/api/v1/company/ops/jobs/").data["count"] == 0
    assert client_a.get("/api/v1/company/ops/expenses/").data["count"] == 0
    assert client_a.get("/api/v1/company/ops/support/").data["count"] == 0

    if connection.vendor == "postgresql":
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    DO $$
                    BEGIN
                        IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'r2s_rls_verifier') THEN
                            CREATE ROLE r2s_rls_verifier NOLOGIN;
                        END IF;
                    END$$;
                    """
                )
                cursor.execute("GRANT SELECT ON ops_job_postings, ops_expense_claims, ops_support_tickets TO r2s_rls_verifier;")
                cursor.execute("SET LOCAL ROLE r2s_rls_verifier;")
                cursor.execute("SELECT set_config('app.current_tenant_id', %s, true);", [str(tenant_a.id)])
                cursor.execute("SELECT COUNT(*) FROM ops_expense_claims;")
                assert cursor.fetchone()[0] == 0
                cursor.execute("SELECT COUNT(*) FROM ops_support_tickets;")
                assert cursor.fetchone()[0] == 0
                cursor.execute("RESET ROLE;")
