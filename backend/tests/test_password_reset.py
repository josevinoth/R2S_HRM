from decimal import Decimal
import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import SubscriptionPlan
from apps.tenants.services import TenantRegistrationService


@pytest.mark.django_db
def test_forgot_and_reset_password_end_to_end(settings):
    settings.DEBUG = True
    settings.EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

    seed_rbac_defaults()
    plan = SubscriptionPlan.objects.create(
        plan_name="Starter Reset",
        plan_code="STR_RST",
        monthly_price_per_employee=Decimal("75.00"),
        annual_price_per_employee=Decimal("65.00"),
        minimum_employee_count=10,
        maximum_employee_count=500,
        enabled_modules=["CORE_HR"],
    )
    sa = User.objects.create_superuser(email="sa_rst@r2shrms.com", password="Password123!", first_name="SA")
    TenantRegistrationService.register_customer(
        company_data={"company_name": "Reset Co", "company_email": "co@reset.com"},
        admin_data={"first_name": "Admin", "email": "admin_rst@reset.com", "password": "OldPassword@123"},
        plan_id=plan.id,
        employee_limit=25,
        activate_immediately=True,
        performed_by=sa,
    )

    client = APIClient()
    forgot_res = client.post("/api/v1/auth/forgot-password/", {"email": "admin_rst@reset.com"}, format="json")
    assert forgot_res.status_code == 200
    dev_url = forgot_res.data.get("dev_reset_url", "")
    assert dev_url.startswith("/reset-password?token=")
    token = dev_url.split("token=")[1]

    reset_res = client.post(
        "/api/v1/auth/reset-password/",
        {"token": token, "new_password": "NewStrongPass@2026"},
        format="json",
    )
    assert reset_res.status_code == 200

    # New password works; token cannot be reused
    login_res = client.post(
        "/api/v1/auth/login/",
        {"email": "admin_rst@reset.com", "password": "NewStrongPass@2026"},
        format="json",
    )
    assert login_res.status_code == 200
    reuse_res = client.post(
        "/api/v1/auth/reset-password/",
        {"token": token, "new_password": "AnotherPass@2026"},
        format="json",
    )
    assert reuse_res.status_code == 400
