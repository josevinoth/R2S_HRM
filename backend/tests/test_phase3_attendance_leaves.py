from datetime import date, datetime, time, timedelta
from decimal import Decimal
import pytest
from django.db import connection, transaction
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.attendance.models import AttendanceLog, Holiday, Shift
from apps.attendance.services import AttendanceService
from apps.employees.models import Employee
from apps.leaves.models import LeaveBalance, LeaveRequest, LeaveType
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import SubscriptionPlan
from apps.tenants.services import TenantRegistrationService
from common.tenant_context import tenant_context


@pytest.fixture
def phase3_tenants(db):
    seed_rbac_defaults()
    plan = SubscriptionPlan.objects.create(
        plan_name="Growth",
        plan_code="GROWTH_P3",
        monthly_price_per_employee=Decimal("125.00"),
        annual_price_per_employee=Decimal("125.00"),
        minimum_employee_count=1,
        maximum_employee_count=5000,
        enabled_modules=["CORE_HR", "ATTENDANCE", "LEAVE"],
    )
    sa = User.objects.create_superuser(email="sa_p3@r2shrms.com", password="Password123!", first_name="SA")
    res_a = TenantRegistrationService.register_customer(
        company_data={"company_name": "Alpha P3", "company_email": "a@p3.com"},
        admin_data={"first_name": "Alice", "email": "alice_p3@alpha.com", "password": "Password123!"},
        plan_id=plan.id,
        employee_limit=50,
        activate_immediately=True,
        performed_by=sa,
    )
    res_b = TenantRegistrationService.register_customer(
        company_data={"company_name": "Beta P3", "company_email": "b@p3.com"},
        admin_data={"first_name": "Bob", "email": "bob_p3@beta.com", "password": "Password123!"},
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
def test_phase3_punch_in_out_late_and_regularization(phase3_tenants):
    tenant_a = phase3_tenants["tenant_a"]
    client_a = _auth("alice_p3@alpha.com", "Password123!")

    # Create shift (09:30 - 18:30, 15 min grace)
    s_res = client_a.post(
        "/api/v1/company/time/shifts/",
        {
            "name": "General Shift",
            "code": "GEN",
            "start_time": "09:30:00",
            "end_time": "18:30:00",
            "grace_minutes": 15,
            "is_default": True,
        },
        format="json",
    )
    assert s_res.status_code == 201

    # Create employee & ESS account
    emp_res = client_a.post(
        "/api/v1/company/hr/employees/",
        {
            "employee_code": "A-301",
            "first_name": "Kiran",
            "last_name": "Patel",
            "email": "kiran@alpha.com",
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

    with tenant_context(tenant_a.id):
        emp = Employee.objects.get(pk=emp_id)
        today = date(2026, 12, 21)
        in_dt = timezone.make_aware(datetime.combine(today, time(10, 0)))  # 30 mins late
        out_dt = timezone.make_aware(datetime.combine(today, time(18, 30)))  # 8.5 hrs
        log_in = AttendanceService.punch_in(tenant=tenant_a, employee=emp, now_dt=in_dt)
        assert log_in.is_late is True
        assert log_in.late_minutes == 30
        assert log_in.status == AttendanceLog.Status.LATE

        log_out = AttendanceService.punch_out(tenant=tenant_a, employee=emp, now_dt=out_dt)
        assert log_out.work_hours == Decimal("8.50")

    # ESS Regularization request & HR approval
    ess_client = _auth("kiran@alpha.com", "Password123!")
    reg = ess_client.post(
        "/api/v1/company/time/regularizations/",
        {
            "employee": emp_id,
            "attendance_date": "2026-12-21",
            "requested_check_in": "2026-12-21T09:30:00Z",
            "requested_check_out": "2026-12-21T18:30:00Z",
            "reason": "Biometric gate delay",
        },
        format="json",
    )
    assert reg.status_code == 201
    reg_id = reg.data["id"]

    rev = client_a.post(
        f"/api/v1/company/time/regularizations/{reg_id}/review/",
        {"approve": True, "review_remarks": "Verified"},
        format="json",
    )
    assert rev.status_code == 200
    assert rev.data["data"]["status"] == "Approved"


@pytest.mark.django_db
def test_phase3_leave_balance_workflow_and_holiday_exclusion(phase3_tenants):
    client_a = _auth("alice_p3@alpha.com", "Password123!")

    # Holiday on Wednesday 2026-12-23
    hol = client_a.post(
        "/api/v1/company/time/holidays/",
        {"name": "Founder Day", "date": "2026-12-23", "holiday_type": "Company"},
        format="json",
    )
    assert hol.status_code == 201

    lt = client_a.post(
        "/api/v1/company/leaves/types/",
        {"name": "Casual Leave", "code": "CL", "annual_quota": "12.00"},
        format="json",
    )
    assert lt.status_code == 201
    lt_id = lt.data["id"]

    emp_res = client_a.post(
        "/api/v1/company/hr/employees/",
        {
            "employee_code": "A-302",
            "first_name": "Meera",
            "last_name": "Nair",
            "email": "meera@alpha.com",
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

    # Meera applies Tue Dec 22 to Thu Dec 24 (Wed Dec 23 is holiday -> 2.00 days!)
    ess_client = _auth("meera@alpha.com", "Password123!")
    lv_res = ess_client.post(
        "/api/v1/company/leaves/ess/",
        {
            "leave_type": lt_id,
            "start_date": "2026-12-22",
            "end_date": "2026-12-24",
            "reason": "Family trip",
        },
        format="json",
    )
    assert lv_res.status_code == 201
    assert Decimal(lv_res.data["data"]["total_days"]) == Decimal("2.00")
    lv_id = lv_res.data["data"]["id"]

    # Balance should show pending=2.00, available=10.00
    bal_res = ess_client.get("/api/v1/company/leaves/ess/")
    assert Decimal(bal_res.data["balances"][0]["pending"]) == Decimal("2.00")
    assert Decimal(bal_res.data["balances"][0]["available"]) == Decimal("10.00")

    # Employee cannot approve their own leave (lacks approve_leave)
    forbidden = ess_client.post(f"/api/v1/company/leaves/requests/{lv_id}/review/", {"approve": True}, format="json")
    assert forbidden.status_code == 403

    # HR Admin approves leave -> used=2.00, pending=0.00
    app_res = client_a.post(f"/api/v1/company/leaves/requests/{lv_id}/review/", {"approve": True}, format="json")
    assert app_res.status_code == 200
    assert app_res.data["data"]["status"] == "Approved"

    bal_after = ess_client.get("/api/v1/company/leaves/ess/")
    assert Decimal(bal_after.data["balances"][0]["used"]) == Decimal("2.00")
    assert Decimal(bal_after.data["balances"][0]["pending"]) == Decimal("0.00")


@pytest.mark.django_db
def test_phase3_cross_tenant_isolation_and_rls(phase3_tenants):
    tenant_a = phase3_tenants["tenant_a"]
    tenant_b = phase3_tenants["tenant_b"]

    with tenant_context(tenant_b.id):
        Shift.objects.create(
            tenant=tenant_b, name="Beta Shift", code="BETA", start_time=time(9, 0), end_time=time(18, 0)
        )
        LeaveType.objects.create(tenant=tenant_b, name="Sick Leave", code="SL", annual_quota=Decimal("8.00"))

    client_a = _auth("alice_p3@alpha.com", "Password123!")
    assert client_a.get("/api/v1/company/time/shifts/").data["count"] == 0
    assert client_a.get("/api/v1/company/leaves/types/").data["count"] == 0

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
                cursor.execute("GRANT SELECT ON att_shifts, lv_types TO r2s_rls_verifier;")
                cursor.execute("SET LOCAL ROLE r2s_rls_verifier;")
                cursor.execute("SELECT set_config('app.current_tenant_id', %s, true);", [str(tenant_a.id)])
                cursor.execute("SELECT COUNT(*) FROM att_shifts;")
                assert cursor.fetchone()[0] == 0
                cursor.execute("SELECT COUNT(*) FROM lv_types;")
                assert cursor.fetchone()[0] == 0
                cursor.execute("RESET ROLE;")
