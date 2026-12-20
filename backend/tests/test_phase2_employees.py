from datetime import date
from decimal import Decimal
import pytest
from django.db import connection, transaction
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.employees.models import Department, Designation, Employee, EmployeeDocument
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import SubscriptionPlan
from apps.tenants.services import TenantRegistrationService
from common.tenant_context import tenant_context


@pytest.fixture
def phase2_tenants(db):
    seed_rbac_defaults()
    plan = SubscriptionPlan.objects.create(
        plan_name="Growth",
        plan_code="GROWTH_P2",
        monthly_price_per_employee=Decimal("125.00"),
        annual_price_per_employee=Decimal("125.00"),
        minimum_employee_count=1,
        maximum_employee_count=5000,
        enabled_modules=["CORE_HR", "ATTENDANCE", "LEAVE"],
    )
    sa = User.objects.create_superuser(email="sa_p2@r2shrms.com", password="Password123!", first_name="SA")
    res_a = TenantRegistrationService.register_customer(
        company_data={"company_name": "Alpha P2", "company_email": "a@p2.com"},
        admin_data={"first_name": "Alice", "email": "alice_p2@alpha.com", "password": "Password123!"},
        plan_id=plan.id,
        employee_limit=2,
        activate_immediately=True,
        performed_by=sa,
    )
    res_b = TenantRegistrationService.register_customer(
        company_data={"company_name": "Beta P2", "company_email": "b@p2.com"},
        admin_data={"first_name": "Bob", "email": "bob_p2@beta.com", "password": "Password123!"},
        plan_id=plan.id,
        employee_limit=10,
        activate_immediately=True,
        performed_by=sa,
    )
    return {"tenant_a": res_a["tenant"], "tenant_b": res_b["tenant"]}


def _auth_client(email, password):
    c = APIClient()
    r = c.post("/api/v1/auth/login/", {"email": email, "password": password}, format="json")
    assert r.status_code == 200
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")
    return c


@pytest.mark.django_db
def test_phase2_employee_lifecycle_org_chart_and_limit(phase2_tenants):
    client_a = _auth_client("alice_p2@alpha.com", "Password123!")

    # Create department & designation
    dept = client_a.post("/api/v1/company/hr/departments/", {"name": "Engineering", "code": "ENG"}, format="json")
    assert dept.status_code == 201
    desig = client_a.post("/api/v1/company/hr/designations/", {"title": "VP Eng", "code": "VPE", "level": "L7"}, format="json")
    assert desig.status_code == 201

    # Create manager & direct report (employee_limit=2)
    mgr = client_a.post(
        "/api/v1/company/hr/employees/",
        {
            "employee_code": "A-001",
            "first_name": "Maya",
            "last_name": "Rao",
            "email": "maya@alpha.com",
            "department": dept.data["id"],
            "designation": desig.data["id"],
            "employment_status": "Onboarding",
        },
        format="json",
    )
    assert mgr.status_code == 201
    mgr_id = mgr.data["data"]["id"]

    # Onboarding tasks auto-created
    tasks = client_a.get(f"/api/v1/company/hr/employees/{mgr_id}/onboarding/")
    assert tasks.status_code == 200
    assert len(tasks.data["results"]) == 5

    # Confirm employee lifecycle
    lc = client_a.post(
        f"/api/v1/company/hr/employees/{mgr_id}/lifecycle/",
        {"event_type": "Confirmed", "effective_date": "2026-12-19"},
        format="json",
    )
    assert lc.status_code == 201

    # Second employee reporting to Maya
    dev = client_a.post(
        "/api/v1/company/hr/employees/",
        {
            "employee_code": "A-002",
            "first_name": "Rohan",
            "last_name": "Verma",
            "email": "rohan@alpha.com",
            "reporting_manager": mgr_id,
            "employment_status": "Active",
        },
        format="json",
    )
    assert dev.status_code == 201

    # 3rd active employee must be blocked by employee_limit=2
    blocked = client_a.post(
        "/api/v1/company/hr/employees/",
        {
            "employee_code": "A-003",
            "first_name": "Extra",
            "last_name": "User",
            "email": "extra@alpha.com",
            "employment_status": "Active",
        },
        format="json",
    )
    assert blocked.status_code == 400

    # Org chart shows Maya -> Rohan
    org = client_a.get("/api/v1/company/hr/employees/org-chart/")
    assert org.status_code == 200
    assert len(org.data["data"]) == 1
    assert org.data["data"][0]["employee_code"] == "A-001"
    assert org.data["data"][0]["children"][0]["employee_code"] == "A-002"


@pytest.mark.django_db
def test_phase2_cross_tenant_isolation_and_rls(phase2_tenants):
    tenant_a = phase2_tenants["tenant_a"]
    tenant_b = phase2_tenants["tenant_b"]

    with tenant_context(tenant_b.id):
        dept_b = Department.objects.create(tenant=tenant_b, name="Finance", code="FIN")
        emp_b = Employee.objects.create(
            tenant=tenant_b,
            employee_code="B-100",
            first_name="Beta",
            last_name="Emp",
            email="betaemp@beta.com",
            department=dept_b,
            employment_status="Active",
        )
        EmployeeDocument.objects.create(tenant=tenant_b, employee=emp_b, title="Beta PAN", category="Tax")

    client_a = _auth_client("alice_p2@alpha.com", "Password123!")
    assert client_a.get("/api/v1/company/hr/employees/").data["count"] == 0
    assert client_a.get(f"/api/v1/company/hr/employees/{emp_b.id}/").status_code == 404
    assert client_a.get("/api/v1/company/hr/departments/").data["count"] == 0
    assert client_a.get("/api/v1/company/hr/documents/").data["count"] == 0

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
                cursor.execute("GRANT SELECT ON hr2_employees TO r2s_rls_verifier;")
                cursor.execute("SET LOCAL ROLE r2s_rls_verifier;")
                cursor.execute("SELECT set_config('app.current_tenant_id', %s, true);", [str(tenant_a.id)])
                cursor.execute("SELECT COUNT(*) FROM hr2_employees;")
                assert cursor.fetchone()[0] == 0
                cursor.execute("RESET ROLE;")


@pytest.mark.django_db
def test_phase2_ess_self_service_and_bulk_import(phase2_tenants):
    client_b = _auth_client("bob_p2@beta.com", "Password123!")
    csv_data = "employee_code,first_name,last_name,email,employment_status\nB-201,Neha,Kulkarni,neha@beta.com,Active"
    imp = client_b.post("/api/v1/company/hr/employees/bulk-import/", {"csv_content": csv_data}, format="json")
    assert imp.status_code == 201
    assert imp.data["created"] == 1

    emp = Employee.unscoped_objects.get(tenant=phase2_tenants["tenant_b"], employee_code="B-201")
    ess_res = client_b.post(
        f"/api/v1/company/hr/employees/{emp.id}/create-ess-account/",
        {"password": "Password123!"},
        format="json",
    )
    assert ess_res.status_code == 200

    ess_client = _auth_client("neha@beta.com", "Password123!")
    me = ess_client.get("/api/v1/company/hr/ess/me/")
    assert me.status_code == 200
    assert me.data["employee"]["employee_code"] == "B-201"
    upd = ess_client.patch("/api/v1/company/hr/ess/me/", {"phone": "9876543210"}, format="json")
    assert upd.status_code == 200
    assert upd.data["employee"]["phone"] == "9876543210"


@pytest.mark.django_db
def test_department_and_designation_auto_codes(phase2_tenants):
    client_a = _auth_client("alice_p2@alpha.com", "Password123!")
    d_res = client_a.post("/api/v1/company/hr/departments/", {"name": "Product"}, format="json")
    assert d_res.status_code == 201
    assert d_res.data["code"] == f"DEP_{d_res.data['id']:04d}"

    g_res = client_a.post("/api/v1/company/hr/designations/", {"title": "Principal Architect", "level": "L5"}, format="json")
    assert g_res.status_code == 201
    assert g_res.data["code"] == f"DES_{g_res.data['id']:04d}"
