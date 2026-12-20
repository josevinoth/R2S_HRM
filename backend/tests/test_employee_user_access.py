from decimal import Decimal
import pytest
from rest_framework.test import APIClient

from apps.accounts.models import TenantMembership, User
from apps.permissions.models import Role
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import SubscriptionPlan
from apps.tenants.services import TenantRegistrationService


@pytest.fixture
def access_tenants(db):
    seed_rbac_defaults()
    plan = SubscriptionPlan.objects.create(
        plan_name="Starter Access",
        plan_code="STR_ACC",
        monthly_price_per_employee=Decimal("75.00"),
        annual_price_per_employee=Decimal("65.00"),
        minimum_employee_count=10,
        maximum_employee_count=500,
        enabled_modules=["CORE_HR", "ATTENDANCE", "LEAVE"],
    )
    sa = User.objects.create_superuser(email="sa_acc@r2shrms.com", password="Password123!", first_name="SA")
    res_a = TenantRegistrationService.register_customer(
        company_data={"company_name": "Alpha Acc", "company_email": "a@acc.com"},
        admin_data={"first_name": "Alice", "email": "alice_acc@alpha.com", "password": "Password123!"},
        plan_id=plan.id,
        employee_limit=25,
        activate_immediately=True,
        performed_by=sa,
    )
    res_b = TenantRegistrationService.register_customer(
        company_data={"company_name": "Beta Acc", "company_email": "b@acc.com"},
        admin_data={"first_name": "Bob", "email": "bob_acc@beta.com", "password": "Password123!"},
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
def test_pull_employee_for_user_access_manual_disable_and_auto_revoke_on_termination(access_tenants):
    tenant_a = access_tenants["tenant_a"]
    client_a = _auth("alice_acc@alpha.com", "Password123!")
    client_b = _auth("bob_acc@beta.com", "Password123!")

    emp_role = Role.objects.filter(tenant=None, code="EMPLOYEE").first()
    emp_res = client_a.post(
        "/api/v1/company/hr/employees/",
        {"employee_code": "EA-01", "first_name": "Meera", "last_name": "Roy", "email": "meera@alpha.com", "employment_status": "Active"},
        format="json",
    )
    emp_id = emp_res.data["data"]["id"]

    # Create user pulled from Employee Directory
    u_res = client_a.post(
        "/api/v1/company/users/",
        {
            "employee_id": emp_id,
            "first_name": "Meera",
            "last_name": "Roy",
            "email": "meera@alpha.com",
            "role_id": emp_role.id,
            "password": "MeeraPass@2026",
        },
        format="json",
    )
    assert u_res.status_code == 201
    user_id = u_res.data["user"]["id"]

    # Verify employee login works and list shows employee link
    _auth("meera@alpha.com", "MeeraPass@2026")
    users_list = client_a.get("/api/v1/company/users/").data["results"]
    meera_row = next(r for r in users_list if r["id"] == user_id)
    assert meera_row["employee_code"] == "EA-01"
    assert meera_row["employment_status"] == "Active"

    # Manual Disable Access -> login rejected
    dis_res = client_a.patch(f"/api/v1/company/users/{user_id}/", {"status": "Suspended"}, format="json")
    assert dis_res.status_code == 200
    assert dis_res.data["status"] == "Suspended"
    bad_login = APIClient().post("/api/v1/auth/login/", {"email": "meera@alpha.com", "password": "MeeraPass@2026"}, format="json")
    assert bad_login.status_code in (401, 403)

    # Restore Access -> login works again
    assert client_a.patch(f"/api/v1/company/users/{user_id}/", {"status": "Active"}, format="json").status_code == 200
    _auth("meera@alpha.com", "MeeraPass@2026")

    # Terminate employee -> automatically revokes access
    term_res = client_a.post(
        f"/api/v1/company/hr/employees/{emp_id}/lifecycle/",
        {"event_type": "Terminated", "effective_date": "2026-12-20", "remarks": "Contract ended"},
        format="json",
    )
    assert term_res.status_code == 201
    assert User.objects.get(pk=user_id).status == "Suspended"
    assert TenantMembership.objects.get(tenant=tenant_a, user_id=user_id).is_active is False
    assert APIClient().post("/api/v1/auth/login/", {"email": "meera@alpha.com", "password": "MeeraPass@2026"}, format="json").status_code in (401, 403)

    # Cannot grant login access to terminated employee
    blocked = client_a.post(
        "/api/v1/company/users/",
        {"employee_id": emp_id, "first_name": "Meera", "last_name": "Roy", "email": "meera2@alpha.com", "role_id": emp_role.id},
        format="json",
    )
    assert blocked.status_code == 400

    # Cross-tenant guard
    assert client_b.patch(f"/api/v1/company/users/{user_id}/", {"status": "Active"}, format="json").status_code == 404


@pytest.mark.django_db
def test_super_admin_and_company_edit_and_remove_users(access_tenants):
    from apps.employees.models import Employee
    from common.tenant_context import tenant_context

    tenant_a = access_tenants["tenant_a"]
    sa_client = _auth("sa_acc@r2shrms.com", "Password123!")
    client_a = _auth("alice_acc@alpha.com", "Password123!")
    client_b = _auth("bob_acc@beta.com", "Password123!")

    # 1. Super Admin adds user to Tenant A
    add_res = sa_client.post(
        f"/api/v1/saas/tenants/{tenant_a.id}/users/",
        {
            "first_name": "Kiran",
            "last_name": "Nair",
            "email": "kiran@alpha.com",
            "phone": "+91 9811122233",
            "password": "KiranPass@2026",
            "role_code": "COMPANY_ADMIN",
        },
        format="json",
    )
    assert add_res.status_code == 201
    kiran = User.objects.get(email="kiran@alpha.com")

    # 2. Super Admin edits user's name, email, phone, role & password via tenant user endpoint
    hr_role = Role.objects.get(tenant=None, code="HR_ADMIN")
    upd_res = sa_client.patch(
        f"/api/v1/saas/tenants/{tenant_a.id}/users/{kiran.id}/",
        {
            "first_name": "KiranEdited",
            "last_name": "Nair",
            "email": "kiran.edited@alpha.com",
            "phone": "+91 9900011122",
            "role_id": hr_role.id,
            "password": "NewKiranPass@2026",
        },
        format="json",
    )
    assert upd_res.status_code == 200
    _auth("kiran.edited@alpha.com", "NewKiranPass@2026")

    # Verify list reflects updated fields
    t_users = sa_client.get(f"/api/v1/saas/tenants/{tenant_a.id}/users/").data["results"]
    kiran_row = next(r for r in t_users if r["id"] == kiran.id)
    assert kiran_row["full_name"] == "KiranEdited Nair"
    assert kiran_row["phone"] == "+91 9900011122"
    assert "HR Admin" in kiran_row["roles"]

    # 3. Cross-tenant guard: Tenant B cannot PATCH or DELETE Tenant A user
    assert client_b.patch(f"/api/v1/company/users/{kiran.id}/", {"first_name": "Hacked"}, format="json").status_code == 404
    assert client_b.delete(f"/api/v1/company/users/{kiran.id}/").status_code == 404

    # 4. Super Admin removes user via tenant endpoint -> User deleted, re-addable cleanly
    rem_res = sa_client.delete(f"/api/v1/saas/tenants/{tenant_a.id}/users/{kiran.id}/")
    assert rem_res.status_code == 200
    assert not User.objects.filter(pk=kiran.id).exists()

    # 5. Company Admin links employee user, edits, then removes portal access -> Employee preserved!
    emp_res = client_a.post(
        "/api/v1/company/hr/employees/",
        {"employee_code": "EA-99", "first_name": "Dev", "last_name": "Sen", "email": "dev@alpha.com", "employment_status": "Active"},
        format="json",
    )
    emp_id = emp_res.data["data"]["id"]
    emp_role = Role.objects.get(tenant=None, code="EMPLOYEE")
    u_res = client_a.post(
        "/api/v1/company/users/",
        {
            "employee_id": emp_id,
            "first_name": "Dev",
            "last_name": "Sen",
            "email": "dev@alpha.com",
            "role_id": emp_role.id,
            "password": "DevPass@2026",
        },
        format="json",
    )
    assert u_res.status_code == 201
    dev_id = u_res.data["user"]["id"]

    # Edit phone + password via Company Admin
    assert (
        client_a.patch(
            f"/api/v1/company/users/{dev_id}/",
            {"first_name": "Devansh", "phone": "+91 9123456780", "password": "DevPassNew@2026"},
            format="json",
        ).status_code
        == 200
    )
    _auth("dev@alpha.com", "DevPassNew@2026")

    # Remove portal access via Company Admin -> Employee survives with user=None
    del_co = client_a.delete(f"/api/v1/company/users/{dev_id}/")
    assert del_co.status_code == 200
    assert not User.objects.filter(pk=dev_id).exists()
    with tenant_context(tenant_a.id):
        emp_obj = Employee.objects.get(pk=emp_id)
        assert emp_obj.user is None

    # 6. Platform User Directory safety guards (cannot delete self or last Super Admin)
    sa_user = User.objects.get(email="sa_acc@r2shrms.com")
    assert sa_client.delete(f"/api/v1/saas/users/{sa_user.id}/").status_code == 400
    bob = User.objects.get(email="bob_acc@beta.com")
    assert sa_client.patch(f"/api/v1/saas/users/{bob.id}/", {"phone": "+91 9000000001"}, format="json").status_code == 200
    assert User.objects.get(pk=bob.id).phone == "+91 9000000001"
