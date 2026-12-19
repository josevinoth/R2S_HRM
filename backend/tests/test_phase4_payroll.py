from datetime import date
from decimal import Decimal
import pytest
from django.db import connection, transaction
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.attendance.models import AttendanceLog
from apps.core.models import StatutoryConfiguration
from apps.employees.models import Employee
from apps.payroll.models import EmployeeCompensation, PayrollRun, Payslip
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import SubscriptionPlan
from apps.tenants.services import TenantRegistrationService
from common.tenant_context import tenant_context


@pytest.fixture
def phase4_tenants(db):
    seed_rbac_defaults()
    plan = SubscriptionPlan.objects.create(
        plan_name="Growth",
        plan_code="GROWTH_P4",
        monthly_price_per_employee=Decimal("125.00"),
        annual_price_per_employee=Decimal("125.00"),
        minimum_employee_count=1,
        maximum_employee_count=5000,
        enabled_modules=["CORE_HR", "ATTENDANCE", "LEAVE", "PAYROLL"],
    )
    sa = User.objects.create_superuser(email="sa_p4@r2shrms.com", password="Password123!", first_name="SA")
    res_a = TenantRegistrationService.register_customer(
        company_data={"company_name": "Alpha P4", "company_email": "a@p4.com"},
        admin_data={"first_name": "Alice", "email": "alice_p4@alpha.com", "password": "Password123!"},
        plan_id=plan.id,
        employee_limit=50,
        activate_immediately=True,
        performed_by=sa,
    )
    res_b = TenantRegistrationService.register_customer(
        company_data={"company_name": "Beta P4", "company_email": "b@p4.com"},
        admin_data={"first_name": "Bob", "email": "bob_p4@beta.com", "password": "Password123!"},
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
def test_phase4_db_driven_indian_payroll_lop_and_statutory_reports(phase4_tenants):
    tenant_a = phase4_tenants["tenant_a"]
    client_a = _auth("alice_p4@alpha.com", "Password123!")

    # 1. Seed DB-driven Indian statutory rules
    seed_res = client_a.post("/api/v1/company/payroll/statutory/seed-defaults/", {"financial_year": "2026-2027"}, format="json")
    assert seed_res.status_code == 200
    assert seed_res.data["created_rules"] >= 6

    # 2. Create employee + ESS account
    emp_res = client_a.post(
        "/api/v1/company/hr/employees/",
        {
            "employee_code": "P-101",
            "first_name": "Vikram",
            "last_name": "Joshi",
            "email": "vikram@alpha.com",
            "employment_status": "Active",
        },
        format="json",
    )
    emp_id = emp_res.data["data"]["id"]
    client_a.post(
        f"/api/v1/company/hr/employees/{emp_id}/create-ess-account/",
        {"password": "Password123!"},
        format="json",
    )

    # 3. Assign Compensation (Basic 30,000 + HRA 15,000 + Special 15,000 = 60,000/mo, New Regime, Maharashtra)
    comp_res = client_a.post(
        "/api/v1/company/payroll/compensations/",
        {
            "employee": emp_id,
            "ctc_annual": "720000.00",
            "basic_monthly": "30000.00",
            "hra_monthly": "15000.00",
            "special_allowance_monthly": "15000.00",
            "tax_regime": "New",
            "work_state": "Maharashtra",
            "effective_from": "2026-04-01",
            "pf_applicable": True,
            "esi_applicable": True,
            "pt_applicable": True,
            "lwf_applicable": True,
        },
        format="json",
    )
    assert comp_res.status_code == 201

    # 4. Record 1 Absent day in Dec 2026 -> LOP = 1.00 (paid 30/31)
    with tenant_context(tenant_a.id):
        AttendanceLog.objects.create(
            tenant=tenant_a,
            employee_id=emp_id,
            attendance_date=date(2026, 12, 10),
            status=AttendanceLog.Status.ABSENT,
        )

    # 5. Process Dec 2026 payroll (December also triggers Maharashtra LWF 25.00)
    run_res = client_a.post("/api/v1/company/payroll/runs/process/", {"month": 12, "year": 2026}, format="json")
    assert run_res.status_code == 201
    run_id = run_res.data["data"]["id"]

    ps_res = client_a.get(f"/api/v1/company/payroll/runs/{run_id}/payslips/")
    ps = ps_res.data["results"][0]
    assert Decimal(ps["lop_days"]) == Decimal("1.00")
    assert Decimal(ps["gross_earnings"]) < Decimal("60000.00")
    assert Decimal(ps["pf_employee"]) == Decimal("1800.00")  # 12% of 15,000 ceiling from DB
    assert Decimal(ps["esi_employee"]) == Decimal("0.00")  # Gross > 21,000 ceiling
    assert Decimal(ps["professional_tax"]) == Decimal("200.00")  # Maharashtra PT slab
    assert Decimal(ps["lwf_employee"]) == Decimal("25.00")  # Dec LWF

    # 6. Verify DB-driven statutory config: changing PF ceiling in DB changes PF output without code changes
    with tenant_context(tenant_a.id):
        pf_rule = StatutoryConfiguration.objects.get(tenant=tenant_a, statutory_type="PF")
        pf_rule.config_data["cap_at_ceiling"] = False
        pf_rule.save()

    run_res_2 = client_a.post("/api/v1/company/payroll/runs/process/", {"month": 12, "year": 2026}, format="json")
    ps2 = client_a.get(f"/api/v1/company/payroll/runs/{run_res_2.data['data']['id']}/payslips/").data["results"][0]
    assert Decimal(ps2["pf_employee"]) > Decimal("1800.00")

    # 7. Employee cannot see unpublished payslip or approve payroll
    ess_client = _auth("vikram@alpha.com", "Password123!")
    assert len(ess_client.get("/api/v1/company/payroll/ess/").data["payslips"]) == 0
    assert ess_client.post(f"/api/v1/company/payroll/runs/{run_id}/approve/").status_code == 403

    # 8. Approve payroll -> ESS can now see published payslip + PF statutory report works
    app_res = client_a.post(f"/api/v1/company/payroll/runs/{run_id}/approve/")
    assert app_res.status_code == 200
    assert len(ess_client.get("/api/v1/company/payroll/ess/").data["payslips"]) == 1

    rep_res = client_a.get(f"/api/v1/company/payroll/runs/{run_id}/statutory-report/?type=PF")
    assert rep_res.status_code == 200
    assert rep_res.data["data"]["report_type"] == "PF"
    assert len(rep_res.data["data"]["rows"]) == 1


@pytest.mark.django_db
def test_phase4_cross_tenant_isolation_and_rls(phase4_tenants):
    tenant_a = phase4_tenants["tenant_a"]
    tenant_b = phase4_tenants["tenant_b"]

    with tenant_context(tenant_b.id):
        emp_b = Employee.objects.create(
            tenant=tenant_b, employee_code="B-401", first_name="Beta", last_name="Pay", email="bpay@beta.com", employment_status="Active"
        )
        EmployeeCompensation.objects.create(
            tenant=tenant_b,
            employee=emp_b,
            ctc_annual=Decimal("600000.00"),
            basic_monthly=Decimal("25000.00"),
            effective_from=date(2026, 4, 1),
        )
        run_b = PayrollRun.objects.create(
            tenant=tenant_b, month=12, year=2026, financial_year="2026-2027", pay_date=date(2026, 12, 31)
        )
        Payslip.objects.create(
            tenant=tenant_b, payroll_run=run_b, employee=emp_b, working_days=Decimal("31"), paid_days=Decimal("31"), net_pay=Decimal("25000.00")
        )

    client_a = _auth("alice_p4@alpha.com", "Password123!")
    assert client_a.get("/api/v1/company/payroll/compensations/").data["count"] == 0
    assert client_a.get("/api/v1/company/payroll/runs/").data["count"] == 0
    assert client_a.get(f"/api/v1/company/payroll/runs/{run_b.id}/").status_code == 404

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
                cursor.execute("GRANT SELECT ON pay_runs, pay_payslips, pay_employee_compensations TO r2s_rls_verifier;")
                cursor.execute("SET LOCAL ROLE r2s_rls_verifier;")
                cursor.execute("SELECT set_config('app.current_tenant_id', %s, true);", [str(tenant_a.id)])
                cursor.execute("SELECT COUNT(*) FROM pay_payslips;")
                assert cursor.fetchone()[0] == 0
                cursor.execute("SELECT COUNT(*) FROM pay_runs;")
                assert cursor.fetchone()[0] == 0
                cursor.execute("RESET ROLE;")
