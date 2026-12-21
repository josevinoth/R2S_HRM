from datetime import date, timedelta
from decimal import Decimal
import pytest
from django.db import connection, transaction
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.employees.models import Employee
from apps.enterprise.models import Announcement, Asset, CompanyPolicy
from apps.enterprise.tasks import check_expiring_subscriptions_task
from apps.leaves.models import LeaveBalance, LeaveType
from apps.payroll.models import EmployeeCompensation
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import SubscriptionPlan
from apps.tenants.services import TenantRegistrationService
from common.tenant_context import tenant_context


@pytest.fixture
def phase6_tenants(db):
    seed_rbac_defaults()
    plan = SubscriptionPlan.objects.create(
        plan_name="Enterprise",
        plan_code="ENT_P6",
        monthly_price_per_employee=Decimal("175.00"),
        annual_price_per_employee=Decimal("150.00"),
        minimum_employee_count=1,
        maximum_employee_count=5000,
        enabled_modules=["CORE_HR", "ATTENDANCE", "LEAVE", "PAYROLL", "ASSETS", "OFFBOARDING"],
    )
    sa = User.objects.create_superuser(email="sa_p6@r2shrms.com", password="Password123!", first_name="SA")
    res_a = TenantRegistrationService.register_customer(
        company_data={"company_name": "Alpha P6", "company_email": "a@p6.com"},
        admin_data={"first_name": "Alice", "email": "alice_p6@alpha.com", "password": "Password123!"},
        plan_id=plan.id,
        employee_limit=50,
        activate_immediately=True,
        performed_by=sa,
    )
    res_b = TenantRegistrationService.register_customer(
        company_data={"company_name": "Beta P6", "company_email": "b@p6.com"},
        admin_data={"first_name": "Bob", "email": "bob_p6@beta.com", "password": "Password123!"},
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
def test_phase6_asset_clearance_blocks_fnf_until_returned_and_settles(phase6_tenants):
    tenant_a = phase6_tenants["tenant_a"]
    client_a = _auth("alice_p6@alpha.com", "Password123!")

    emp_res = client_a.post(
        "/api/v1/company/hr/employees/",
        {"employee_code": "X-601", "first_name": "Ritu", "last_name": "Kapoor", "email": "ritu@alpha.com", "employment_status": "Active"},
        format="json",
    )
    emp_id = emp_res.data["data"]["id"]

    # Compensation (Basic 26,000/mo -> 1,000/day) + 5 paid leave days
    with tenant_context(tenant_a.id):
        EmployeeCompensation.objects.create(
            tenant=tenant_a, employee_id=emp_id, ctc_annual=Decimal("600000.00"),
            basic_monthly=Decimal("26000.00"), effective_from=date(2026, 4, 1),
        )
        lt = LeaveType.objects.create(tenant=tenant_a, name="Earned Leave", code="EL", annual_quota=Decimal("5.00"), is_paid=True)
        LeaveBalance.objects.create(tenant=tenant_a, employee_id=emp_id, leave_type=lt, year=2026, allocated=Decimal("5.00"))

    # Assign Laptop asset
    asset_res = client_a.post(
        "/api/v1/company/enterprise/assets/",
        {
            "asset_tag": "LAP-001",
            "name": "MacBook Pro",
            "category": "Laptop",
            "make": "Apple",
            "model_name": "MacBook Pro 14 M3",
        },
        format="json",
    )
    assert asset_res.status_code == 201
    asset = asset_res.data
    assert asset["make"] == "Apple"
    assert asset["model_name"] == "MacBook Pro 14 M3"
    assert client_a.post(f"/api/v1/company/enterprise/assets/{asset['id']}/assign/", {"employee_id": emp_id}, format="json").status_code == 200

    # Cannot delete assigned asset
    assert client_a.delete(f"/api/v1/company/enterprise/assets/{asset['id']}/").status_code == 400

    # Submit resignation
    exit_res = client_a.post(
        "/api/v1/company/enterprise/exits/",
        {"employee": emp_id, "resignation_date": "2026-12-01", "last_working_day": "2026-12-31", "reason": "Higher studies"},
        format="json",
    )
    assert exit_res.status_code == 201
    exit_id = exit_res.data["data"]["id"]

    # F&F blocked while laptop is still assigned
    blocked = client_a.post(f"/api/v1/company/enterprise/exits/{exit_id}/settle/", {}, format="json")
    assert blocked.status_code == 400
    assert "asset(s)" in blocked.data["error"]["message"]

    # Return asset -> F&F settlement succeeds (5 * 1,000 = 5,000.00)
    assert client_a.post(f"/api/v1/company/enterprise/assets/{asset['id']}/return-asset/").status_code == 200
    settled = client_a.post(f"/api/v1/company/enterprise/exits/{exit_id}/settle/", {"gratuity_amount": "10000.00"}, format="json")
    assert settled.status_code == 200
    assert Decimal(settled.data["data"]["leave_encashment_amount"]) == Decimal("5000.00")
    assert Decimal(settled.data["data"]["fnf_net_payable"]) == Decimal("15000.00")


@pytest.mark.django_db
def test_phase6_policies_announcements_celery_and_rls(phase6_tenants):
    tenant_a = phase6_tenants["tenant_a"]
    tenant_b = phase6_tenants["tenant_b"]

    with tenant_context(tenant_b.id):
        Asset.objects.create(tenant=tenant_b, asset_tag="B-LAP-1", name="Beta Laptop")
        Announcement.objects.create(tenant=tenant_b, title="Beta Secret", content="Private")
        CompanyPolicy.objects.create(tenant=tenant_b, title="Beta Policy", code="BP1", content="Private")

    client_a = _auth("alice_p6@alpha.com", "Password123!")
    assert client_a.get("/api/v1/company/enterprise/assets/").data["count"] == 0
    assert client_a.get("/api/v1/company/enterprise/announcements/").data["count"] == 0
    assert client_a.get("/api/v1/company/enterprise/policies/").data["count"] == 0

    # Scheduled task iterates tenants safely
    task_res = check_expiring_subscriptions_task(days_ahead=365)
    assert task_res["processed"] >= 2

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
                cursor.execute("GRANT SELECT ON ent_assets, ent_announcements, ent_policies TO r2s_rls_verifier;")
                cursor.execute("SET LOCAL ROLE r2s_rls_verifier;")
                cursor.execute("SELECT set_config('app.current_tenant_id', %s, true);", [str(tenant_a.id)])
                cursor.execute("SELECT COUNT(*) FROM ent_assets;")
                assert cursor.fetchone()[0] == 0
                cursor.execute("SELECT COUNT(*) FROM ent_announcements;")
                assert cursor.fetchone()[0] == 0
                cursor.execute("RESET ROLE;")
