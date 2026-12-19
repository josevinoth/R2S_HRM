from decimal import Decimal
import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.core.models import EmployeeRecord
from apps.leaves.models import LeaveBalance
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import SubscriptionPlan
from apps.tenants.services import TenantRegistrationService
from common.tenant_context import tenant_context


@pytest.fixture
def ref_client(db):
    seed_rbac_defaults()
    plan = SubscriptionPlan.objects.create(
        plan_name="Growth",
        plan_code="GROWTH_REF",
        monthly_price_per_employee=Decimal("125.00"),
        annual_price_per_employee=Decimal("105.00"),
        minimum_employee_count=1,
        maximum_employee_count=5000,
        enabled_modules=["CORE_HR", "ATTENDANCE", "LEAVE"],
    )
    sa = User.objects.create_superuser(email="sa_ref@r2shrms.com", password="Password123!", first_name="SA")
    res = TenantRegistrationService.register_customer(
        company_data={"company_name": "Ref Corp", "company_email": "ref@corp.com"},
        admin_data={"first_name": "Alice", "email": "alice_ref@corp.com", "password": "Password123!"},
        plan_id=plan.id,
        employee_limit=50,
        activate_immediately=True,
        performed_by=sa,
    )
    c = APIClient()
    r = c.post("/api/v1/auth/login/", {"email": "alice_ref@corp.com", "password": "Password123!"}, format="json")
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")
    return c, res["tenant"]


@pytest.mark.django_db
def test_downstream_delete_protection_and_edit_propagation(ref_client):
    client, tenant = ref_client

    dept = client.post("/api/v1/company/hr/departments/", {"name": "Engineering", "code": "235"}, format="json").data
    desig = client.post("/api/v1/company/hr/designations/", {"title": "Engineer", "code": "123", "level": "1"}, format="json").data

    emp = client.post(
        "/api/v1/company/hr/employees/",
        {
            "employee_code": "R-001",
            "first_name": "Karan",
            "last_name": "Mehta",
            "email": "karan@corp.com",
            "department": dept["id"],
            "designation": desig["id"],
            "employment_status": "Active",
        },
        format="json",
    ).data["data"]

    with tenant_context(tenant.id):
        EmployeeRecord.objects.create(
            tenant=tenant, employee_code="R-001", first_name="Karan", last_name="Mehta",
            email="karan@corp.com", department="Engineering", designation="Engineer",
        )

    # 1. Deleting linked Department & Designation MUST be blocked
    del_dept = client.delete(f"/api/v1/company/hr/departments/{dept['id']}/")
    assert del_dept.status_code == 400
    assert "employee(s)" in del_dept.data["error"]["message"]

    del_desig = client.delete(f"/api/v1/company/hr/designations/{desig['id']}/")
    assert del_desig.status_code == 400
    assert "employee(s)" in del_desig.data["error"]["message"]

    # 2. Editing Department & Designation updates all downstream items
    upd_dept = client.patch(f"/api/v1/company/hr/departments/{dept['id']}/", {"name": "Product Engineering", "code": "ENG"}, format="json")
    assert upd_dept.status_code == 200
    upd_desig = client.patch(f"/api/v1/company/hr/designations/{desig['id']}/", {"title": "Senior Engineer", "code": "SE1"}, format="json")
    assert upd_desig.status_code == 200

    emp_after = client.get(f"/api/v1/company/hr/employees/{emp['id']}/").data
    assert emp_after["department_name"] == "Product Engineering"
    assert emp_after["designation_title"] == "Senior Engineer"

    with tenant_context(tenant.id):
        rec = EmployeeRecord.objects.get(employee_code="R-001")
        assert rec.department == "Product Engineering"
        assert rec.designation == "Senior Engineer"

    # 3. Delink employee -> now deleting Department & Designation succeeds
    delink = client.patch(f"/api/v1/company/hr/employees/{emp['id']}/", {"department": None, "designation": None}, format="json")
    assert delink.status_code == 200

    assert client.delete(f"/api/v1/company/hr/departments/{dept['id']}/").status_code == 204
    assert client.delete(f"/api/v1/company/hr/designations/{desig['id']}/").status_code == 204


@pytest.mark.django_db
def test_leave_type_edit_propagates_to_leave_balances_and_delete_blocked(ref_client):
    client, tenant = ref_client
    lt = client.post("/api/v1/company/leaves/types/", {"name": "Casual Leave", "code": "CL", "annual_quota": "12.00"}, format="json").data
    client.post("/api/v1/company/hr/employees/", {"employee_code": "L-1", "first_name": "Test", "last_name": "Emp", "email": "l1@corp.com", "employment_status": "Active"}, format="json")
    client.post("/api/v1/company/leaves/balances/allocate-year/", {"year": timezone.now().year}, format="json")

    # Cannot delete leave type while balances exist
    assert client.delete(f"/api/v1/company/leaves/types/{lt['id']}/").status_code == 400

    # Updating quota updates downstream LeaveBalance
    client.patch(f"/api/v1/company/leaves/types/{lt['id']}/", {"annual_quota": "15.00"}, format="json")
    with tenant_context(tenant.id):
        bal = LeaveBalance.objects.get(leave_type_id=lt["id"], year=timezone.now().year)
        assert bal.allocated == Decimal("15.00")
