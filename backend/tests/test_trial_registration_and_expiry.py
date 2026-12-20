from datetime import date, timedelta
import pytest
from django.core import mail
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.notifications.models import EmailNotificationLog
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import Subscription


@pytest.mark.django_db
def test_trial_registration_uniqueness_email_module_gating_and_expiry_denial():
    seed_rbac_defaults()
    anon = APIClient()

    # 1. Public trial options endpoint
    opt_res = anon.get("/api/v1/auth/trial-options/")
    assert opt_res.status_code == 200
    assert opt_res.data["trial_days"] == 14
    assert any(m["code"] == "PAYROLL" for m in opt_res.data["modules"])

    # 2. Register company with 14-day trial & specific demo modules
    reg_payload = {
        "company_name": "Trial Acme Pvt Ltd",
        "first_name": "Priya",
        "last_name": "Sharma",
        "email": "priya@trialacme.com",
        "phone": "+91 9876543210",
        "employee_count": 120,
        "password": "TrialPass@2026",
        "confirm_password": "TrialPass@2026",
        "selected_modules": ["CORE_HR", "ATTENDANCE", "PAYROLL"],
    }
    reg_res = anon.post("/api/v1/auth/register-trial/", reg_payload, format="json")
    assert reg_res.status_code == 201
    assert reg_res.data["enabled_modules"] == ["CORE_HR", "ATTENDANCE", "PAYROLL"]
    expected_end = str(date.today() + timedelta(days=14))
    assert reg_res.data["trial_end_date"] == expected_end
    assert "/login" in reg_res.data["login_url"]

    # Welcome email logged with login link
    email_log = EmailNotificationLog.objects.filter(recipient_email="priya@trialacme.com").first()
    assert email_log is not None
    assert email_log.status == EmailNotificationLog.Status.SENT
    assert email_log.template_name == "trial_welcome"
    assert len(mail.outbox) >= 1
    assert "/login" in mail.outbox[-1].body

    # 3. Duplicate company name rejected (case-insensitive)
    dup_co = {
        **reg_payload,
        "company_name": "  trial acme pvt ltd  ",
        "email": "other@trialacme.com",
    }
    assert anon.post("/api/v1/auth/register-trial/", dup_co, format="json").status_code == 400

    # 4. Same user email cannot register again (case-insensitive)
    dup_email = {
        **reg_payload,
        "company_name": "Another Brand New Co",
        "email": "PRIYA@TRIALACME.COM",
    }
    assert anon.post("/api/v1/auth/register-trial/", dup_email, format="json").status_code == 400

    # 5. Login succeeds during 14-day trial and exposes only selected demo modules
    login_res = anon.post(
        "/api/v1/auth/login/",
        {"email": "priya@trialacme.com", "password": "TrialPass@2026"},
        format="json",
    )
    assert login_res.status_code == 200
    assert login_res.data["enabled_modules"] == ["CORE_HR", "ATTENDANCE", "PAYROLL"]
    assert login_res.data["tenant"]["is_trial"] is True
    assert str(login_res.data["tenant"]["trial_end_date"]) == expected_end

    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_res.data['access']}")

    # Registered demo modules work; unselected modules are blocked (403)
    assert client.get("/api/v1/company/hr/employees/").status_code == 200
    assert client.get("/api/v1/company/time/logs/").status_code == 200
    assert client.get("/api/v1/company/leaves/requests/").status_code == 403
    assert client.get("/api/v1/company/ops/jobs/").status_code == 403

    # 6. Simulate day 15 (after 14-day trial expires) -> access denied on existing token and new login
    sub = Subscription.objects.get(tenant_id=login_res.data["tenant"]["id"])
    assert sub.grace_period_days == 0
    expired_day = date.today() - timedelta(days=1)
    sub.end_date = expired_day
    sub.trial_end_date = expired_day
    sub.grace_period_end_date = expired_day
    sub.save()

    assert client.get("/api/v1/company/hr/employees/").status_code == 403
    assert client.get("/api/v1/company/profile/").status_code == 403

    denied_login = anon.post(
        "/api/v1/auth/login/",
        {"email": "priya@trialacme.com", "password": "TrialPass@2026"},
        format="json",
    )
    assert denied_login.status_code == 403
    sub.refresh_from_db()
    assert sub.subscription_status == Subscription.Status.EXPIRED
    assert User.objects.filter(email="priya@trialacme.com").exists()
