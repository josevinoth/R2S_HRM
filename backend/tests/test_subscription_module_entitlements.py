from decimal import Decimal
import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import SubscriptionPlan
from apps.subscriptions.services import SubscriptionService
from apps.tenants.services import TenantRegistrationService


@pytest.mark.django_db
def test_subscription_module_entitlements_restrict_unsubscribed_modules():
    seed_rbac_defaults()
    starter_plan = SubscriptionPlan.objects.create(
        plan_name="R2S Starter",
        plan_code="STARTER_ENT",
        monthly_price_per_employee=Decimal("75.00"),
        annual_price_per_employee=Decimal("65.00"),
        minimum_employee_count=10,
        maximum_employee_count=200,
        enabled_modules=["CORE_HR", "ATTENDANCE", "LEAVE"],
    )
    enterprise_plan = SubscriptionPlan.objects.create(
        plan_name="R2S Enterprise",
        plan_code="ENT_UPG",
        monthly_price_per_employee=Decimal("175.00"),
        annual_price_per_employee=Decimal("150.00"),
        minimum_employee_count=10,
        maximum_employee_count=5000,
        enabled_modules=[
            "CORE_HR", "ATTENDANCE", "LEAVE", "PAYROLL",
            "RECRUITMENT", "PERFORMANCE", "EXPENSES", "REPORTS",
            "ASSETS", "OFFBOARDING",
        ],
    )

    sa = User.objects.create_superuser(email="sa_mod@r2shrms.com", password="Password123!", first_name="SA")
    res = TenantRegistrationService.register_customer(
        company_data={"company_name": "Starter Co", "company_email": "starter@co.com"},
        admin_data={"first_name": "Sam", "email": "sam@starter.com", "password": "Password123!"},
        plan_id=starter_plan.id,
        employee_limit=50,
        activate_immediately=True,
        performed_by=sa,
    )
    tenant = res["tenant"]

    client = APIClient()
    login = client.post("/api/v1/auth/login/", {"email": "sam@starter.com", "password": "Password123!"}, format="json")
    assert login.status_code == 200
    assert login.data["enabled_modules"] == ["CORE_HR", "ATTENDANCE", "LEAVE"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

    # Subscribed modules succeed (200)
    assert client.get("/api/v1/company/hr/employees/").status_code == 200
    assert client.get("/api/v1/company/time/shifts/").status_code == 200
    assert client.get("/api/v1/company/leaves/types/").status_code == 200

    # Unsubscribed modules MUST be blocked (403 Forbidden)
    assert client.get("/api/v1/company/payroll/runs/").status_code == 403
    assert client.get("/api/v1/company/ops/jobs/").status_code == 403
    assert client.get("/api/v1/company/ops/cycles/").status_code == 403
    assert client.get("/api/v1/company/ops/expenses/").status_code == 403
    assert client.get("/api/v1/company/ops/reports/analytics/").status_code == 403
    assert client.get("/api/v1/company/enterprise/assets/").status_code == 403
    assert client.get("/api/v1/company/enterprise/exits/").status_code == 403

    # Upgrade subscription -> modules immediately unlock
    SubscriptionService.create_subscription(tenant=tenant, plan=enterprise_plan, employee_count=50)
    assert client.get("/api/v1/company/payroll/runs/").status_code == 200
    assert client.get("/api/v1/company/ops/jobs/").status_code == 200
    assert client.get("/api/v1/company/enterprise/assets/").status_code == 200
