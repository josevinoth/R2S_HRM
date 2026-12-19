from datetime import date
from decimal import Decimal
import pytest
from django.db import connection, transaction
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.attendance.models import Shift
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import SubscriptionPlan
from apps.tenants.services import TenantRegistrationService
from common.tenant_context import tenant_context


@pytest.fixture
def phase7_setup(db):
    seed_rbac_defaults()
    starter = SubscriptionPlan.objects.create(
        plan_name="Starter P7",
        plan_code="STR_P7",
        monthly_price_per_employee=Decimal("75.00"),
        annual_price_per_employee=Decimal("65.00"),
        minimum_employee_count=10,
        maximum_employee_count=500,
        enabled_modules=["CORE_HR", "ATTENDANCE", "LEAVE"],
    )
    enterprise = SubscriptionPlan.objects.create(
        plan_name="Enterprise P7",
        plan_code="ENT_P7",
        monthly_price_per_employee=Decimal("175.00"),
        annual_price_per_employee=Decimal("150.00"),
        minimum_employee_count=10,
        maximum_employee_count=5000,
        enabled_modules=["CORE_HR", "ATTENDANCE", "LEAVE", "PAYROLL", "LEARNING"],
    )
    sa = User.objects.create_superuser(email="sa_p7@r2shrms.com", password="Password123!", first_name="SA")
    res_a = TenantRegistrationService.register_customer(
        company_data={"company_name": "Alpha P7", "company_email": "a@p7.com"},
        admin_data={"first_name": "Alice", "email": "alice_p7@alpha.com", "password": "Password123!"},
        plan_id=starter.id,
        employee_limit=25,
        activate_immediately=True,
        performed_by=sa,
    )
    res_b = TenantRegistrationService.register_customer(
        company_data={"company_name": "Beta P7", "company_email": "b@p7.com"},
        admin_data={"first_name": "Bob", "email": "bob_p7@beta.com", "password": "Password123!"},
        plan_id=enterprise.id,
        employee_limit=25,
        activate_immediately=True,
        performed_by=sa,
    )
    return {
        "starter": starter,
        "enterprise": enterprise,
        "tenant_a": res_a["tenant"],
        "tenant_b": res_b["tenant"],
    }


def _auth(email, password):
    c = APIClient()
    r = c.post("/api/v1/auth/login/", {"email": email, "password": password}, format="json")
    assert r.status_code == 200
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")
    return c


@pytest.mark.django_db
def test_phase7_plan_upgrade_unlocks_learning_and_enforces_starter_restriction(phase7_setup):
    tenant_a = phase7_setup["tenant_a"]
    ent_plan = phase7_setup["enterprise"]

    client_a = _auth("alice_p7@alpha.com", "Password123!")
    # Starter plan must deny LEARNING module access
    assert client_a.get("/api/v1/company/enablement/courses/").status_code == 403

    # Super Admin upgrades Tenant A to Enterprise
    sa_client = _auth("sa_p7@r2shrms.com", "Password123!")
    upgrade_res = sa_client.post(
        f"/api/v1/saas/tenants/{tenant_a.id}/change-plan/",
        {"subscription_plan_id": ent_plan.id, "billing_cycle": "Annual", "employee_limit": 100},
        format="json",
    )
    assert upgrade_res.status_code == 200
    assert upgrade_res.data["tenant"]["employee_limit"] == 100
    assert "LEARNING" in upgrade_res.data["tenant"]["active_subscription"]["enabled_modules"]

    # Immediately unlocked for Tenant A
    me_res = client_a.get("/api/v1/auth/me/")
    assert me_res.status_code == 200
    assert "LEARNING" in me_res.data["enabled_modules"]
    assert client_a.get("/api/v1/company/enablement/courses/").status_code == 200


@pytest.mark.django_db
def test_phase7_weekly_shift_roster_bulk_assign_and_cross_tenant_guard(phase7_setup):
    tenant_a = phase7_setup["tenant_a"]
    tenant_b = phase7_setup["tenant_b"]
    client_a = _auth("alice_p7@alpha.com", "Password123!")
    client_b = _auth("bob_p7@beta.com", "Password123!")

    emp_a = client_a.post(
        "/api/v1/company/hr/employees/",
        {"employee_code": "A-701", "first_name": "Neha", "last_name": "Rao", "email": "neha@alpha.com", "employment_status": "Active"},
        format="json",
    ).data["data"]["id"]
    emp_b = client_b.post(
        "/api/v1/company/hr/employees/",
        {"employee_code": "B-701", "first_name": "Vikram", "last_name": "Das", "email": "vikram@beta.com", "employment_status": "Active"},
        format="json",
    ).data["data"]["id"]

    with tenant_context(tenant_a.id):
        night_shift = Shift.objects.create(
            tenant=tenant_a, name="Night Shift", code="NIGHT", start_time="22:00:00", end_time="06:00:00",
            weekly_off_days=["Sunday"], is_default=False,
        )

    # Reject cross-tenant employee_ids
    bad_assign = client_a.post(
        "/api/v1/company/time/roster/",
        {"employee_ids": [emp_b], "shift_id": night_shift.id, "effective_from": "2026-12-21"},
        format="json",
    )
    assert bad_assign.status_code == 403

    # Bulk assign valid employee
    ok_assign = client_a.post(
        "/api/v1/company/time/roster/",
        {"employee_ids": [emp_a], "shift_id": night_shift.id, "effective_from": "2026-12-21", "effective_to": "2026-12-27"},
        format="json",
    )
    assert ok_assign.status_code == 201
    assert ok_assign.data["assigned_count"] == 1

    roster_res = client_a.get("/api/v1/company/time/roster/?week_start=2026-12-21")
    assert roster_res.status_code == 200
    assert len(roster_res.data["roster"]) == 1
    assert roster_res.data["roster"][0]["days"][0]["shift_code"] == "NIGHT"
    # Sunday (index 6) should mark weekly off
    assert roster_res.data["roster"][0]["days"][6]["is_weekly_off"] is True


@pytest.mark.django_db
def test_phase7_lms_courses_protected_delete_letters_and_postgresql_rls(phase7_setup):
    tenant_a = phase7_setup["tenant_a"]
    tenant_b = phase7_setup["tenant_b"]
    ent_plan = phase7_setup["enterprise"]

    # Upgrade Tenant A so LEARNING is enabled
    sa_client = _auth("sa_p7@r2shrms.com", "Password123!")
    assert sa_client.post(
        f"/api/v1/saas/tenants/{tenant_a.id}/change-plan/",
        {"subscription_plan_id": ent_plan.id, "billing_cycle": "Monthly"},
        format="json",
    ).status_code == 200

    client_a = _auth("alice_p7@alpha.com", "Password123!")
    client_b = _auth("bob_p7@beta.com", "Password123!")

    emp_a = client_a.post(
        "/api/v1/company/hr/employees/",
        {"employee_code": "A-702", "first_name": "Kiran", "last_name": "Sen", "email": "kiran@alpha.com", "employment_status": "Active"},
        format="json",
    ).data["data"]["id"]

    # 1. LMS Course + Enrollment + Protected Delete + Certificate Completion
    course_res = client_a.post(
        "/api/v1/company/enablement/courses/",
        {"code": "POSH-101", "title": "POSH Compliance", "category": "Compliance", "certification_name": "POSH Certified", "is_mandatory": True},
        format="json",
    )
    assert course_res.status_code == 201
    course_id = course_res.data["id"]

    enr_res = client_a.post(
        "/api/v1/company/enablement/enrollments/",
        {"course": course_id, "employee": emp_a},
        format="json",
    )
    assert enr_res.status_code == 201
    enr_id = enr_res.data["data"]["id"]

    # Cannot delete course while employees are enrolled
    assert client_a.delete(f"/api/v1/company/enablement/courses/{course_id}/").status_code == 400

    # Complete course & verify certificate number
    prog_res = client_a.post(
        f"/api/v1/company/enablement/enrollments/{enr_id}/update-progress/",
        {"progress_percent": 100},
        format="json",
    )
    assert prog_res.status_code == 200
    assert prog_res.data["data"]["status"] == "Completed"
    assert prog_res.data["data"]["certificate_number"].startswith(f"R2S-CERT-{tenant_a.id}-")

    # 2. HR Letter Request & Issue
    ltr_res = client_a.post(
        "/api/v1/company/enablement/letters/",
        {"employee": emp_a, "letter_type": "Bonafide", "purpose": "Bank Account Opening"},
        format="json",
    )
    assert ltr_res.status_code == 201
    ltr_id = ltr_res.data["data"]["id"]

    issue_res = client_a.post(f"/api/v1/company/enablement/letters/{ltr_id}/issue/", {}, format="json")
    assert issue_res.status_code == 200
    assert issue_res.data["data"]["status"] == "Issued"
    assert "Alpha P7" in issue_res.data["data"]["letter_content"]
    assert "A-702" in issue_res.data["data"]["letter_content"]

    # 3. Cross-Tenant API & PostgreSQL RLS Isolation
    assert len(client_b.get("/api/v1/company/enablement/courses/").data["results"]) == 0
    assert len(client_b.get("/api/v1/company/enablement/letters/").data["results"]) == 0
    assert client_b.get(f"/api/v1/company/enablement/letters/{ltr_id}/").status_code == 404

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
                cur.execute(
                    "GRANT SELECT ON enb_training_courses, enb_employee_trainings, enb_hr_letter_requests TO r2s_rls_verifier;"
                )
                cur.execute("SET LOCAL ROLE r2s_rls_verifier;")
                cur.execute("SELECT set_config('app.bypass_rls', 'off', true);")
                cur.execute("SELECT set_config('app.current_tenant_id', %s, true);", [str(tenant_b.id)])
                cur.execute("SELECT COUNT(*) FROM enb_training_courses;")
                assert cur.fetchone()[0] == 0
                cur.execute("SELECT COUNT(*) FROM enb_employee_trainings;")
                assert cur.fetchone()[0] == 0
                cur.execute("SELECT COUNT(*) FROM enb_hr_letter_requests;")
                assert cur.fetchone()[0] == 0
                cur.execute("RESET ROLE;")
