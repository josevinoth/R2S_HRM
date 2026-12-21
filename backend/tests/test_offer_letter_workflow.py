from datetime import date, timedelta
from decimal import Decimal
import pytest
from django.core import mail
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.notifications.models import Notification
from apps.operations.models import CandidateApplication, CandidateOffer
from apps.payroll.models import EmployeeCompensation, RoleCompensationTemplate
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import SubscriptionPlan
from apps.tenants.services import TenantRegistrationService


@pytest.fixture
def offer_tenants(db):
    seed_rbac_defaults()
    plan = SubscriptionPlan.objects.create(
        plan_name="Enterprise Offer Test",
        plan_code="ENT_OFFER_TEST",
        monthly_price_per_employee=Decimal("175.00"),
        annual_price_per_employee=Decimal("150.00"),
        minimum_employee_count=1,
        maximum_employee_count=5000,
        enabled_modules=["CORE_HR", "PAYROLL", "RECRUITMENT"],
    )
    sa = User.objects.create_superuser(email="sa_offer@r2shrms.com", password="Password123!", first_name="SA")
    res_a = TenantRegistrationService.register_customer(
        company_data={"company_name": "Orion Tech Ltd", "company_email": "hr@orion.example"},
        admin_data={"first_name": "Asha", "last_name": "Rao", "email": "asha@orion.example", "password": "Password123!"},
        plan_id=plan.id,
        employee_limit=50,
        activate_immediately=True,
        performed_by=sa,
    )
    res_b = TenantRegistrationService.register_customer(
        company_data={"company_name": "Zenith Corp", "company_email": "hr@zenith.example"},
        admin_data={"first_name": "Vikram", "last_name": "Sen", "email": "vikram@zenith.example", "password": "Password123!"},
        plan_id=plan.id,
        employee_limit=50,
        activate_immediately=True,
        performed_by=sa,
    )
    return {"tenant_a": res_a["tenant"], "tenant_b": res_b["tenant"]}


def _login(email, password="Password123!"):
    client = APIClient()
    res = client.post("/api/v1/auth/login/", {"email": email, "password": password}, format="json")
    assert res.status_code == 200
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
    return client


@pytest.mark.django_db
def test_role_compensation_offer_rollout_acceptance_hr_processing(offer_tenants):
    client_a = _login("asha@orion.example")
    client_b = _login("vikram@zenith.example")

    # 1. Create Department & Designation in Tenant A
    dept = client_a.post("/api/v1/company/hr/departments/", {"name": "Engineering"}, format="json")
    assert dept.status_code == 201
    desig = client_a.post(
        "/api/v1/company/hr/designations/",
        {"title": "Senior Engineer", "level": "L4", "department": dept.data["id"]},
        format="json",
    )
    assert desig.status_code == 201
    desig_id = desig.data["id"]

    # 2. Create Role-Wise Salary Compensation Template
    band = client_a.post(
        "/api/v1/company/ops/role-compensations/",
        {
            "designation": desig_id,
            "ctc_annual": "1200000.00",
            "basic_monthly": "50000.00",
            "hra_monthly": "20000.00",
            "conveyance_monthly": "1600.00",
            "special_allowance_monthly": "28400.00",
            "variable_pay_annual": "50000.00",
            "joining_bonus": "0.00",
            "work_state": "Karnataka",
            "tax_regime": "New",
        },
        format="json",
    )
    assert band.status_code == 201
    band_id = band.data["data"]["id"]

    # Tenant B cannot see or reference Tenant A's role template or designation
    assert client_b.get("/api/v1/company/ops/role-compensations/").data["count"] == 0
    cross_band = client_b.post(
        "/api/v1/company/ops/role-compensations/",
        {
            "designation": desig_id,
            "ctc_annual": "900000.00",
            "basic_monthly": "37500.00",
        },
        format="json",
    )
    assert cross_band.status_code in (400, 403)
    assert RoleCompensationTemplate.unscoped_objects.count() == 1

    # 3. Create Job Opening & Candidate
    job = client_a.post(
        "/api/v1/company/ops/jobs/",
        {
            "title": "Senior Backend Engineer",
            "department": dept.data["id"],
            "designation": desig_id,
            "location": "Bengaluru",
            "description": "Build scalable Python & React systems.",
        },
        format="json",
    )
    assert job.status_code == 201

    cand = client_a.post(
        "/api/v1/company/ops/candidates/",
        {
            "job_posting": job.data["id"],
            "full_name": "Meera Iyer",
            "email": "meera.iyer@candidate.example",
            "phone": "+91 9876543210",
            "gender": "Female",
            "experience_years": "5.5",
        },
        format="json",
    )
    assert cand.status_code == 201
    cand_id = cand.data["id"]

    # 4. Release Offer Letter with MODIFIED compensation above role band (14.5L instead of 12L + joining bonus)
    mail.outbox.clear()
    joining_dt = (date.today() + timedelta(days=21)).isoformat()
    valid_dt = (date.today() + timedelta(days=7)).isoformat()
    release_res = client_a.post(
        f"/api/v1/company/ops/candidates/{cand_id}/release-offer/",
        {
            "role_template": band_id,
            "offered_designation": desig_id,
            "department": dept.data["id"],
            "offered_role_title": "Senior Backend Engineer",
            "work_location": "Bengaluru",
            "employment_type": "Full-Time",
            "proposed_joining_date": joining_dt,
            "offer_valid_until": valid_dt,
            "ctc_annual": "1450000.00",
            "basic_monthly": "60000.00",
            "hra_monthly": "24000.00",
            "conveyance_monthly": "1600.00",
            "special_allowance_monthly": "35233.33",
            "variable_pay_annual": "100000.00",
            "joining_bonus": "50000.00",
            "work_state": "Karnataka",
            "tax_regime": "New",
            "compensation_notes": "Approved higher CTC for 5.5 yrs distributed systems experience",
        },
        format="json",
    )
    assert release_res.status_code == 201
    offer_data = release_res.data["offer"]
    offer_token = offer_data["offer_token"]
    assert offer_data["ctc_annual"] == "1450000.00"
    assert offer_data["joining_bonus"] == "50000.00"
    assert release_res.data["data"]["stage"] == CandidateApplication.Stage.OFFERED

    # Candidate email contains offer acceptance link
    assert len(mail.outbox) >= 1
    assert "meera.iyer@candidate.example" in mail.outbox[-1].to
    assert f"/offer-acceptance?token={offer_token}" in mail.outbox[-1].body

    # 5. Public candidate views & accepts the offer via tokenized link
    anon = APIClient()
    pub_get = anon.get(f"/api/v1/public/offers/{offer_token}/")
    assert pub_get.status_code == 200
    assert pub_get.data["data"]["candidate"]["full_name"] == "Meera Iyer"
    assert pub_get.data["data"]["compensation"]["ctc_annual"] == "1450000.00"

    mail.outbox.clear()
    pub_accept = anon.post(
        f"/api/v1/public/offers/{offer_token}/respond/",
        {
            "decision": "Accepted",
            "signature_name": "Meera Iyer",
            "remarks": "Excited to join on proposed date!",
        },
        format="json",
    )
    assert pub_accept.status_code == 200
    assert pub_accept.data["data"]["status"] == CandidateOffer.Status.ACCEPTED

    # Re-submitting on an already accepted offer is rejected cleanly
    dup_resp = anon.post(
        f"/api/v1/public/offers/{offer_token}/respond/",
        {"decision": "Declined", "remarks": "Changed mind"},
        format="json",
    )
    assert dup_resp.status_code == 400

    # Candidate stage updated & HR notified both in-app and via email
    cand_ref = CandidateApplication.unscoped_objects.get(pk=cand_id)
    assert cand_ref.stage == CandidateApplication.Stage.OFFER_ACCEPTED
    hr_user = User.objects.get(email="asha@orion.example")
    assert Notification.objects.filter(
        tenant=offer_tenants["tenant_a"], user=hr_user, category="Recruitment", title__icontains="Accepted"
    ).exists()
    assert any("asha@orion.example" in m.to and "Offer Accepted" in m.subject for m in mail.outbox)

    # Tenant B cannot convert Tenant A's candidate
    assert client_b.post(f"/api/v1/company/ops/candidates/{cand_id}/convert-to-employee/", {}, format="json").status_code == 404

    # 6. Post-acceptance HR processing -> converts to Onboarding Employee & applies modified offer salary
    conv = client_a.post(f"/api/v1/company/ops/candidates/{cand_id}/convert-to-employee/", {}, format="json")
    assert conv.status_code == 201
    assert conv.data["compensation_applied"] is True
    emp_id = conv.data["employee_id"]

    emp_comp = EmployeeCompensation.unscoped_objects.get(tenant=offer_tenants["tenant_a"], employee_id=emp_id)
    assert emp_comp.ctc_annual == Decimal("1450000.00")
    assert emp_comp.basic_monthly == Decimal("60000.00")
    assert emp_comp.hra_monthly == Decimal("24000.00")
    assert emp_comp.other_allowances_monthly == Decimal("1600.00")
    assert emp_comp.work_state == "Karnataka"

    offer_obj = CandidateOffer.unscoped_objects.get(offer_token=offer_token)
    assert offer_obj.hr_processed is True

    # 7. Verify all new offer & joining stages are accepted cleanly by move-stage
    for st in ("Offer Accepted", "Offer Rejected", "Offer On Hold", "Offer Withdrawn", "Joined", "No Show"):
        mv = client_a.post(f"/api/v1/company/ops/candidates/{cand_id}/move-stage/", {"stage": st}, format="json")
        assert mv.status_code == 200
        assert mv.data["data"]["stage"] == st
