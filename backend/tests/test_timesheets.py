from datetime import date
from decimal import Decimal
import pytest
from django.db import connection, transaction
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.attendance.models import AttendanceLog, Shift
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import SubscriptionPlan
from apps.tenants.services import TenantRegistrationService
from common.tenant_context import tenant_context


@pytest.fixture
def timesheet_tenants(db):
    seed_rbac_defaults()
    plan = SubscriptionPlan.objects.create(
        plan_name="Starter TS",
        plan_code="STR_TS",
        monthly_price_per_employee=Decimal("75.00"),
        annual_price_per_employee=Decimal("65.00"),
        minimum_employee_count=10,
        maximum_employee_count=500,
        enabled_modules=["CORE_HR", "ATTENDANCE", "LEAVE"],
    )
    sa = User.objects.create_superuser(email="sa_ts@r2shrms.com", password="Password123!", first_name="SA")
    res_a = TenantRegistrationService.register_customer(
        company_data={"company_name": "Alpha TS", "company_email": "a@ts.com"},
        admin_data={"first_name": "Alice", "email": "alice_ts@alpha.com", "password": "Password123!"},
        plan_id=plan.id,
        employee_limit=25,
        activate_immediately=True,
        performed_by=sa,
    )
    res_b = TenantRegistrationService.register_customer(
        company_data={"company_name": "Beta TS", "company_email": "b@ts.com"},
        admin_data={"first_name": "Bob", "email": "bob_ts@beta.com", "password": "Password123!"},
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
def test_non_biometric_timesheet_workflow_syncs_attendance_and_blocks_biometric_users(timesheet_tenants):
    tenant_a = timesheet_tenants["tenant_a"]
    tenant_b = timesheet_tenants["tenant_b"]
    client_a = _auth("alice_ts@alpha.com", "Password123!")
    client_b = _auth("bob_ts@beta.com", "Password123!")

    with tenant_context(tenant_a.id):
        Shift.objects.create(
            tenant=tenant_a, name="General Shift", code="GEN", start_time="09:00:00", end_time="18:00:00",
            full_day_hours=Decimal("8.00"), half_day_hours=Decimal("4.00"), is_default=True,
        )

    emp_non_bio = client_a.post(
        "/api/v1/company/hr/employees/",
        {"employee_code": "NB-01", "first_name": "Maya", "last_name": "Joshi", "email": "maya@alpha.com", "employment_status": "Active"},
        format="json",
    ).data["data"]["id"]

    emp_bio = client_a.post(
        "/api/v1/company/hr/employees/",
        {"employee_code": "BIO-01", "first_name": "Arun", "last_name": "Nair", "email": "arun@alpha.com", "employment_status": "Active", "biometric_enabled": True},
        format="json",
    ).data["data"]["id"]

    # Toggle check & biometric block test
    blocked = client_a.post(
        "/api/v1/company/time/timesheets/",
        {"employee": emp_bio, "week_start_date": "2026-12-21"},
        format="json",
    )
    assert blocked.status_code == 400
    assert "Biometric" in blocked.data["error"]["message"]

    # Non-biometric employee opens weekly sheet
    ts_res = client_a.post(
        "/api/v1/company/time/timesheets/",
        {"employee": emp_non_bio, "week_start_date": "2026-12-21"},
        format="json",
    )
    assert ts_res.status_code == 201
    ts_id = ts_res.data["data"]["id"]

    # Add Full Day (8.5h) on Monday and Half Day (4.5h) on Tuesday
    e1 = client_a.post(
        f"/api/v1/company/time/timesheets/{ts_id}/add-entry/",
        {"work_date": "2026-12-21", "project_name": "Client Portal", "task_description": "API build", "hours_worked": "8.50", "is_billable": True},
        format="json",
    )
    assert e1.status_code == 201
    e2 = client_a.post(
        f"/api/v1/company/time/timesheets/{ts_id}/add-entry/",
        {"work_date": "2026-12-22", "project_name": "Internal", "task_description": "Review", "hours_worked": "4.50", "is_billable": False},
        format="json",
    )
    assert e2.status_code == 201
    assert Decimal(e2.data["data"]["total_hours"]) == Decimal("13.00")
    assert Decimal(e2.data["data"]["billable_hours"]) == Decimal("8.50")

    # Submit and Approve
    assert client_a.post(f"/api/v1/company/time/timesheets/{ts_id}/submit/", {}, format="json").status_code == 200
    rev = client_a.post(f"/api/v1/company/time/timesheets/{ts_id}/review/", {"approve": True}, format="json")
    assert rev.status_code == 200
    assert rev.data["data"]["status"] == "Approved"

    # Verify synced AttendanceLogs
    with tenant_context(tenant_a.id):
        mon_log = AttendanceLog.objects.get(tenant=tenant_a, employee_id=emp_non_bio, attendance_date=date(2026, 12, 21))
        tue_log = AttendanceLog.objects.get(tenant=tenant_a, employee_id=emp_non_bio, attendance_date=date(2026, 12, 22))
        assert mon_log.source == AttendanceLog.Source.TIMESHEET
        assert mon_log.work_hours == Decimal("8.50")
        assert mon_log.status == AttendanceLog.Status.PRESENT
        assert tue_log.work_hours == Decimal("4.50")
        assert tue_log.status == AttendanceLog.Status.HALF_DAY

    # Cross-Tenant API & PostgreSQL RLS isolation
    assert len(client_b.get("/api/v1/company/time/timesheets/").data["results"]) == 0
    assert client_b.get(f"/api/v1/company/time/timesheets/{ts_id}/").status_code == 404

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
                cur.execute("GRANT SELECT ON att_timesheets, att_timesheet_entries TO r2s_rls_verifier;")
                cur.execute("SET LOCAL ROLE r2s_rls_verifier;")
                cur.execute("SELECT set_config('app.bypass_rls', 'off', true);")
                cur.execute("SELECT set_config('app.current_tenant_id', %s, true);", [str(tenant_b.id)])
                cur.execute("SELECT COUNT(*) FROM att_timesheets;")
                assert cur.fetchone()[0] == 0
                cur.execute("SELECT COUNT(*) FROM att_timesheet_entries;")
                assert cur.fetchone()[0] == 0
                cur.execute("RESET ROLE;")
