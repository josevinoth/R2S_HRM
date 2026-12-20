from datetime import date
from decimal import Decimal
import pytest
from django.db import connection, transaction
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.leaves.models import LeaveBalance, LeaveType
from apps.payroll.models import EmployeeCompensation, EmployeeLoan, LoanRepayment, Payslip
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import Invoice, SubscriptionPlan
from apps.tenants.services import TenantRegistrationService
from common.tenant_context import tenant_context


@pytest.fixture
def phase8_setup(db):
    seed_rbac_defaults()
    plan = SubscriptionPlan.objects.create(
        plan_name="Enterprise P8",
        plan_code="ENT_P8",
        monthly_price_per_employee=Decimal("175.00"),
        annual_price_per_employee=Decimal("150.00"),
        minimum_employee_count=10,
        maximum_employee_count=5000,
        enabled_modules=["CORE_HR", "ATTENDANCE", "LEAVE", "PAYROLL"],
    )
    sa = User.objects.create_superuser(email="sa_p8@r2shrms.com", password="Password123!", first_name="SA")
    res_a = TenantRegistrationService.register_customer(
        company_data={"company_name": "Alpha P8", "company_email": "a@p8.com"},
        admin_data={"first_name": "Alice", "email": "alice_p8@alpha.com", "password": "Password123!"},
        plan_id=plan.id,
        employee_limit=25,
        activate_immediately=True,
        performed_by=sa,
    )
    res_b = TenantRegistrationService.register_customer(
        company_data={"company_name": "Beta P8", "company_email": "b@p8.com"},
        admin_data={"first_name": "Bob", "email": "bob_p8@beta.com", "password": "Password123!"},
        plan_id=plan.id,
        employee_limit=25,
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
def test_phase8_employee_loan_and_payroll_emi_recovery(phase8_setup):
    tenant_a = phase8_setup["tenant_a"]
    client_a = _auth("alice_p8@alpha.com", "Password123!")

    emp_id = client_a.post(
        "/api/v1/company/hr/employees/",
        {"employee_code": "P8-001", "first_name": "Rohan", "last_name": "Mehta", "email": "rohan@alpha.com", "employment_status": "Active"},
        format="json",
    ).data["data"]["id"]

    with tenant_context(tenant_a.id):
        EmployeeCompensation.objects.create(
            tenant=tenant_a,
            employee_id=emp_id,
            ctc_annual=Decimal("600000.00"),
            basic_monthly=Decimal("30000.00"),
            hra_monthly=Decimal("10000.00"),
            special_allowance_monthly=Decimal("10000.00"),
            effective_from=date(2026, 4, 1),
            pf_applicable=False,
            esi_applicable=False,
            pt_applicable=False,
            lwf_applicable=False,
        )

    # Request & Approve 10,000 loan @ 5,000 EMI/month
    loan_res = client_a.post(
        "/api/v1/company/payroll/loans/",
        {
            "employee": emp_id,
            "loan_type": "Salary Advance",
            "principal_amount": "10000.00",
            "tenure_months": 2,
            "monthly_emi": "5000.00",
            "start_deduction_date": "2026-12-01",
            "reason": "Relocation advance",
        },
        format="json",
    )
    assert loan_res.status_code == 201
    loan_id = loan_res.data["data"]["id"]
    assert client_a.post(f"/api/v1/company/payroll/loans/{loan_id}/approve/", {}, format="json").status_code == 200

    # Month 1 Payroll (12/2026) -> recovers 5,000
    run1 = client_a.post("/api/v1/company/payroll/runs/process/", {"month": 12, "year": 2026}, format="json")
    assert run1.status_code == 201
    with tenant_context(tenant_a.id):
        ps1 = Payslip.objects.get(tenant=tenant_a, payroll_run_id=run1.data["data"]["id"], employee_id=emp_id)
        loan_obj = EmployeeLoan.objects.get(pk=loan_id)
        assert ps1.loan_recovery == Decimal("5000.00")
        assert loan_obj.outstanding_balance == Decimal("5000.00")
        assert loan_obj.status == EmployeeLoan.Status.ACTIVE

    # Month 2 Payroll (01/2027) -> recovers remaining 5,000 and closes loan
    run2 = client_a.post("/api/v1/company/payroll/runs/process/", {"month": 1, "year": 2027}, format="json")
    assert run2.status_code == 201
    with tenant_context(tenant_a.id):
        loan_obj = EmployeeLoan.objects.get(pk=loan_id)
        assert loan_obj.outstanding_balance == Decimal("0.00")
        assert loan_obj.status == EmployeeLoan.Status.CLOSED
        assert LoanRepayment.objects.filter(loan=loan_obj).count() == 2


@pytest.mark.django_db
def test_phase8_comp_off_notifications_invoice_payment_direct_ess_and_rls(phase8_setup):
    tenant_a = phase8_setup["tenant_a"]
    tenant_b = phase8_setup["tenant_b"]
    sa_client = _auth("sa_p8@r2shrms.com", "Password123!")
    client_a = _auth("alice_p8@alpha.com", "Password123!")
    client_b = _auth("bob_p8@beta.com", "Password123!")

    # 1. Direct ESS Password Provisioning
    emp_id = client_a.post(
        "/api/v1/company/hr/employees/",
        {"employee_code": "P8-002", "first_name": "Tara", "last_name": "Singh", "email": "tara@alpha.com", "employment_status": "Active"},
        format="json",
    ).data["data"]["id"]
    ess_res = client_a.post(
        f"/api/v1/company/hr/employees/{emp_id}/create-ess-account/",
        {"password": "TaraPass@2026"},
        format="json",
    )
    assert ess_res.status_code == 200
    assert ess_res.data["status"] == "Active"
    tara_client = _auth("tara@alpha.com", "TaraPass@2026")

    # 2. Employee requests Comp-Off -> HR approves -> COMP LeaveBalance credited + Notification created
    comp_res = tara_client.post(
        "/api/v1/company/leaves/comp-offs/",
        {"worked_date": "2026-12-19", "hours_worked": "8.00", "days_credited": "1.00", "reason": "Release weekend support"},
        format="json",
    )
    assert comp_res.status_code == 201
    comp_id = comp_res.data["data"]["id"]

    rev_res = client_a.post(f"/api/v1/company/leaves/comp-offs/{comp_id}/review/", {"approve": True}, format="json")
    assert rev_res.status_code == 200
    assert rev_res.data["data"]["status"] == "Approved"

    with tenant_context(tenant_a.id):
        comp_type = LeaveType.objects.get(tenant=tenant_a, code="COMP")
        bal = LeaveBalance.objects.get(tenant=tenant_a, employee_id=emp_id, leave_type=comp_type, year=2026)
        assert bal.allocated == Decimal("1.00")

    # Notification Center & Mark All Read
    notif_res = tara_client.get("/api/v1/company/notifications/")
    assert notif_res.status_code == 200
    assert any(not n["is_read"] for n in notif_res.data["results"])
    assert tara_client.post("/api/v1/company/notifications/mark-all-read/", {}, format="json").data["marked_count"] >= 1

    # 3. SaaS Invoice Payment Recording
    inv = Invoice.objects.filter(tenant=tenant_a).first()
    if not inv:
        from apps.subscriptions.services import SubscriptionService
        inv = SubscriptionService.generate_invoice(tenant_a.subscriptions.first())
    pay_res = sa_client.post(
        f"/api/v1/saas/invoices/{inv.id}/record-payment/",
        {"payment_method": "Razorpay Checkout", "payment_reference": "pay_R2S_12345"},
        format="json",
    )
    assert pay_res.status_code == 200
    assert pay_res.data["invoice"]["status"] == "Paid"

    # 4. Cross-Tenant API & PostgreSQL RLS Isolation
    client_a.post(
        "/api/v1/company/payroll/loans/",
        {"employee": emp_id, "principal_amount": "5000.00", "tenure_months": 5},
        format="json",
    )
    assert len(client_b.get("/api/v1/company/payroll/loans/").data["results"]) == 0
    assert len(client_b.get("/api/v1/company/leaves/comp-offs/").data["results"]) == 0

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
                cur.execute("GRANT SELECT ON pay_employee_loans, pay_loan_repayments, lv_comp_offs TO r2s_rls_verifier;")
                cur.execute("SET LOCAL ROLE r2s_rls_verifier;")
                cur.execute("SELECT set_config('app.bypass_rls', 'off', true);")
                cur.execute("SELECT set_config('app.current_tenant_id', %s, true);", [str(tenant_b.id)])
                cur.execute("SELECT COUNT(*) FROM pay_employee_loans;")
                assert cur.fetchone()[0] == 0
                cur.execute("SELECT COUNT(*) FROM lv_comp_offs;")
                assert cur.fetchone()[0] == 0
                cur.execute("RESET ROLE;")
