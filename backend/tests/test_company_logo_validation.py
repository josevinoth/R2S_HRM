import io
from decimal import Decimal
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.subscriptions.models import SubscriptionPlan


def _make_png(width: int, height: int, filename: str = "logo.png") -> SimpleUploadedFile:
    buf = io.BytesIO()
    img = Image.new("RGB", (width, height), color=(37, 99, 235))
    img.save(buf, format="PNG")
    buf.seek(0)
    return SimpleUploadedFile(filename, buf.read(), content_type="image/png")


@pytest.fixture
def sa_client(db):
    plan = SubscriptionPlan.objects.create(
        plan_name="Growth",
        plan_code="GROWTH_LOGO",
        monthly_price_per_employee=Decimal("125.00"),
        annual_price_per_employee=Decimal("105.00"),
        minimum_employee_count=10,
        maximum_employee_count=5000,
    )
    User.objects.create_superuser(email="sa_logo@r2shrms.com", password="Password123!", first_name="SA")
    client = APIClient()
    res = client.post(
        "/api/v1/auth/login/",
        {"email": "sa_logo@r2shrms.com", "password": "Password123!"},
        format="json",
    )
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
    return client, plan


@pytest.mark.django_db
def test_logo_upload_rejects_low_resolution_blurry_image(sa_client):
    client, plan = sa_client
    low_res_logo = _make_png(80, 80, "blurry.png")
    res = client.post(
        "/api/v1/saas/tenants/",
        {
            "company_name": "LowRes Corp",
            "company_email": "info@lowres.com",
            "plan_id": plan.id,
            "employee_limit": 50,
            "admin_first_name": "Ada",
            "admin_email": "ada@lowres.com",
            "company_logo": low_res_logo,
        },
        format="multipart",
    )
    assert res.status_code == 400
    assert "company_logo" in str(res.data)


@pytest.mark.django_db
def test_logo_upload_rejects_oversized_file(sa_client):
    client, plan = sa_client
    # > 2 MB fake payload
    big_file = SimpleUploadedFile("huge.png", b"\x89PNG\r\n\x1a\n" + b"0" * (2 * 1024 * 1024 + 100), content_type="image/png")
    res = client.post(
        "/api/v1/saas/tenants/",
        {
            "company_name": "BigFile Corp",
            "company_email": "info@bigfile.com",
            "plan_id": plan.id,
            "employee_limit": 50,
            "admin_first_name": "Max",
            "admin_email": "max@bigfile.com",
            "company_logo": big_file,
        },
        format="multipart",
    )
    assert res.status_code == 400
    assert "company_logo" in str(res.data)


@pytest.mark.django_db
def test_logo_upload_accepts_valid_crisp_logo(sa_client):
    client, plan = sa_client
    crisp_logo = _make_png(300, 300, "crisp.png")
    res = client.post(
        "/api/v1/saas/tenants/",
        {
            "company_name": "Crisp Logo Corp",
            "company_email": "info@crisp.com",
            "plan_id": plan.id,
            "employee_limit": 50,
            "admin_first_name": "Sam",
            "admin_email": "sam@crisp.com",
            "company_logo": crisp_logo,
        },
        format="multipart",
    )
    assert res.status_code == 201
    assert res.data["tenant"]["company_logo"]
