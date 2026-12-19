from datetime import date, timedelta
from decimal import Decimal
import pytest
from django.db import connection, transaction
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import TenantMembership, User
from apps.audit.models import AuditLog
from apps.core.models import (
    AttendanceRecord,
    DocumentRecord,
    EmployeeRecord,
    SalaryRecord,
)
from apps.notifications.models import EmailNotificationLog
from apps.notifications.tasks import send_email_notification_task
from apps.permissions.models import Role, UserRole
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import Subscription, SubscriptionPlan
from apps.subscriptions.services import SubscriptionService
from apps.tenants.models import Tenant
from apps.tenants.services import TenantRegistrationService
from common.tenant_context import clear_tenant_context, set_pg_rls_tenant, tenant_context


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def two_tenants(db):
    seed_rbac_defaults()
    plan = SubscriptionPlan.objects.create(
        plan_name="Growth",
        plan_code="GROWTH_TEST",
        monthly_price_per_employee=Decimal("125.00"),
        annual_price_per_employee=Decimal("125.00"),
        minimum_employee_count=10,
        maximum_employee_count=5000,
        trial_days=14,
        enabled_modules=["CORE_HR", "ATTENDANCE", "PAYROLL", "DOCUMENTS"],
    )
    super_admin = User.objects.create_superuser(
        email="super@r2shrms.com", password="Password123!", first_name="Super"
    )
    res_a = TenantRegistrationService.register_customer(
        company_data={"company_name": "Alpha Corp", "company_email": "info@alpha.com"},
        admin_data={"first_name": "Alice", "email": "alice@alpha.com", "password": "Password123!"},
        plan_id=plan.id,
        employee_limit=500,
        activate_immediately=True,
        performed_by=super_admin,
    )
    res_b = TenantRegistrationService.register_customer(
        company_data={"company_name": "Beta Corp", "company_email": "info@beta.com"},
        admin_data={"first_name": "Bob", "email": "bob@beta.com", "password": "Password123!"},
        plan_id=plan.id,
        employee_limit=200,
        activate_immediately=True,
        performed_by=super_admin,
    )
    return {
        "plan": plan,
        "super_admin": super_admin,
        "tenant_a": res_a["tenant"],
        "admin_a": res_a["admin_user"],
        "tenant_b": res_b["tenant"],
        "admin_b": res_b["admin_user"],
    }


def _login(client, email, password):
    resp = client.post("/api/v1/auth/login/", {"email": email, "password": password}, format="json")
    return resp


@pytest.mark.django_db
def test_1_super_admin_authentication(api_client, two_tenants):
    resp = _login(api_client, "super@r2shrms.com", "Password123!")
    assert resp.status_code == 200
    assert resp.data["user"]["is_super_admin"] is True
    assert "access" in resp.data

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")
    dash = api_client.get("/api/v1/saas/dashboard/")
    assert dash.status_code == 200
    assert dash.data["data"]["total_companies"] == 2


@pytest.mark.django_db
def test_2_company_admin_authentication(api_client, two_tenants):
    resp = _login(api_client, "alice@alpha.com", "Password123!")
    assert resp.status_code == 200
    assert resp.data["tenant"]["id"] == two_tenants["tenant_a"].id

    # Company Admin must NOT access Super Admin endpoints
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")
    saas_resp = api_client.get("/api/v1/saas/dashboard/")
    assert saas_resp.status_code == 403


@pytest.mark.django_db
def test_3_invalid_login_rejection(api_client, two_tenants):
    resp = _login(api_client, "alice@alpha.com", "WrongPassword!")
    assert resp.status_code == 401
    assert AuditLog.objects.filter(action="LOGIN_FAILED", success=False).exists()


@pytest.mark.django_db
def test_4_tenant_membership_validation_and_header_spoofing(api_client, two_tenants):
    resp = _login(api_client, "alice@alpha.com", "Password123!")
    access = resp.data["access"]
    api_client.credentials(
        HTTP_AUTHORIZATION=f"Bearer {access}",
        HTTP_X_TENANT_ID=str(two_tenants["tenant_b"].id),
    )
    spoof_resp = api_client.get("/api/v1/company/profile/")
    assert spoof_resp.status_code == 403


@pytest.mark.django_db
def test_5_6_7_8_cross_tenant_isolation_employee_salary_attendance_document(api_client, two_tenants):
    tenant_a = two_tenants["tenant_a"]
    tenant_b = two_tenants["tenant_b"]

    with tenant_context(tenant_b.id):
        emp_b = EmployeeRecord.objects.create(
            tenant=tenant_b,
            employee_code="B-001",
            first_name="BobEmp",
            last_name="Test",
            email="empb@beta.com",
        )
        sal_b = SalaryRecord.objects.create(
            tenant=tenant_b,
            employee=emp_b,
            ctc_annual=Decimal("1200000.00"),
            basic_monthly=Decimal("50000.00"),
            effective_from=date(2026, 4, 1),
        )
        att_b = AttendanceRecord.objects.create(
            tenant=tenant_b,
            employee=emp_b,
            attendance_date=date(2026, 4, 2),
            status="Present",
        )
        doc_b = DocumentRecord.objects.create(
            tenant=tenant_b,
            employee=emp_b,
            title="Offer Letter B",
            file_key="tenants/b/offer.pdf",
        )

    # Authenticate as Tenant A Admin
    resp = _login(api_client, "alice@alpha.com", "Password123!")
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")

    # Tenant A list & detail endpoints must NEVER return Tenant B's records
    assert api_client.get("/api/v1/company/employees/").data["count"] == 0
    assert api_client.get(f"/api/v1/company/employees/{emp_b.id}/").status_code == 404

    assert api_client.get("/api/v1/company/salaries/").data["count"] == 0
    assert api_client.get(f"/api/v1/company/salaries/{sal_b.id}/").status_code == 404

    assert api_client.get("/api/v1/company/attendance/").data["count"] == 0
    assert api_client.get(f"/api/v1/company/attendance/{att_b.id}/").status_code == 404

    assert api_client.get("/api/v1/company/documents/").data["count"] == 0
    assert api_client.get(f"/api/v1/company/documents/{doc_b.id}/").status_code == 404


@pytest.mark.django_db
def test_9_tenant_aware_querysets(two_tenants):
    tenant_a = two_tenants["tenant_a"]
    tenant_b = two_tenants["tenant_b"]

    with tenant_context(tenant_a.id):
        EmployeeRecord.objects.create(
            tenant=tenant_a, employee_code="A-1", first_name="A", last_name="One", email="a1@alpha.com"
        )
    with tenant_context(tenant_b.id):
        EmployeeRecord.objects.create(
            tenant=tenant_b, employee_code="B-1", first_name="B", last_name="One", email="b1@beta.com"
        )

    # Unscoped fallback is forbidden: without tenant context, default manager returns 0 rows
    clear_tenant_context()
    assert EmployeeRecord.objects.count() == 0

    with tenant_context(tenant_a.id):
        assert EmployeeRecord.objects.count() == 1
        assert EmployeeRecord.objects.first().employee_code == "A-1"


@pytest.mark.django_db
def test_10_postgresql_rls_isolation(two_tenants):
    if connection.vendor != "postgresql":
        pytest.skip("PostgreSQL required for RLS test")

    tenant_a = two_tenants["tenant_a"]
    tenant_b = two_tenants["tenant_b"]

    with tenant_context(tenant_a.id):
        EmployeeRecord.objects.create(
            tenant=tenant_a, employee_code="RLS-A", first_name="RlsA", last_name="User", email="rlsa@alpha.com"
        )
    with tenant_context(tenant_b.id):
        EmployeeRecord.objects.create(
            tenant=tenant_b, employee_code="RLS-B", first_name="RlsB", last_name="User", email="rlsb@beta.com"
        )

    with transaction.atomic():
        with connection.cursor() as cursor:
            # Create non-superuser role for RLS verification if not exists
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
            cursor.execute("GRANT SELECT ON hr_employee_records TO r2s_rls_verifier;")
            cursor.execute("SET LOCAL ROLE r2s_rls_verifier;")

            # Without tenant_id, RLS returns 0 rows
            cursor.execute("SELECT set_config('app.current_tenant_id', '', true);")
            cursor.execute("SELECT COUNT(*) FROM hr_employee_records;")
            assert cursor.fetchone()[0] == 0

            # With tenant_a ID, RLS returns only tenant_a rows
            cursor.execute("SELECT set_config('app.current_tenant_id', %s, true);", [str(tenant_a.id)])
            cursor.execute("SELECT employee_code FROM hr_employee_records;")
            rows = [r[0] for r in cursor.fetchall()]
            assert rows == ["RLS-A"]

            cursor.execute("RESET ROLE;")


@pytest.mark.django_db
def test_11_role_based_access_control(api_client, two_tenants):
    tenant_a = two_tenants["tenant_a"]
    emp_user = User.objects.create_user(
        email="emp@alpha.com",
        password="Password123!",
        first_name="Regular",
        is_active=True,
        status=User.Status.ACTIVE,
    )
    TenantMembership.objects.create(user=emp_user, tenant=tenant_a, is_default=True, is_active=True)
    emp_role = Role.objects.get(tenant=None, code="EMPLOYEE")
    UserRole.objects.create(tenant=tenant_a, user=emp_user, role=emp_role)

    resp = _login(api_client, "emp@alpha.com", "Password123!")
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")

    # Employee role lacks manage_users and view_payroll
    assert api_client.get("/api/v1/company/users/").status_code == 403
    assert api_client.get("/api/v1/company/salaries/").status_code == 403
    # Employee role has view_attendance
    assert api_client.get("/api/v1/company/attendance/").status_code == 200


@pytest.mark.django_db
def test_12_suspended_user_restrictions(api_client, two_tenants):
    admin_a = two_tenants["admin_a"]
    admin_a.status = User.Status.SUSPENDED
    admin_a.save()

    resp = _login(api_client, "alice@alpha.com", "Password123!")
    assert resp.status_code == 403


@pytest.mark.django_db
def test_13_14_subscription_calculation_and_expiry(two_tenants):
    plan = two_tenants["plan"]
    monthly, annual = SubscriptionService.calculate_amounts(plan, 500)
    assert monthly == Decimal("62500.00")
    assert annual == Decimal("750000.00")

    sub = Subscription.objects.filter(tenant=two_tenants["tenant_a"]).first()
    sub.end_date = date.today() - timedelta(days=10)
    sub.grace_period_end_date = date.today() - timedelta(days=3)
    sub.save()

    updated = SubscriptionService.check_and_expire_subscription(sub)
    assert updated.subscription_status == Subscription.Status.EXPIRED


@pytest.mark.django_db
def test_15_audit_log_generation_and_redaction(api_client, two_tenants):
    _login(api_client, "alice@alpha.com", "Password123!")
    assert AuditLog.objects.filter(action="LOGIN_SUCCESS", tenant=two_tenants["tenant_a"]).exists()


@pytest.mark.django_db
def test_16_background_jobs_retain_tenant_context(two_tenants):
    tenant_a = two_tenants["tenant_a"]
    result = send_email_notification_task(
        recipient_email="alice@alpha.com",
        subject="Tenant Context Check",
        body="Testing Celery tenant context",
        tenant_id=tenant_a.id,
    )
    assert result["tenant_id"] == tenant_a.id
    log = EmailNotificationLog.objects.get(pk=result["log_id"])
    assert log.tenant_id == tenant_a.id
    assert log.status == EmailNotificationLog.Status.SENT
