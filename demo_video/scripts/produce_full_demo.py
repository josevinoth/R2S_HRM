"""
Stages 4–7 — Full HD (1920x1080 @ 30 FPS) SaaS Product Demonstration Producer

Captures live screens from an isolated ephemeral demo company using Playwright,
saves clean 1920x1080 screenshots and per-scene raw recordings, builds animated
opening/closing brand cards (configurable via HR_PRODUCT_BRAND), overlays sleek
lower-third captions without covering content, synchronizes per-scene audio,
mixes subtle corporate background music, and renders the final MP4 in demo_video/final/.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from datetime import date, datetime, time as dt_time, timedelta
from decimal import Decimal
from pathlib import Path
from django.utils import timezone as dj_tz

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

SCRIPT_DIR = Path(__file__).resolve().parent
DEMO_ROOT = SCRIPT_DIR.parent
REPO_ROOT = DEMO_ROOT.parent
BACKEND_DIR = REPO_ROOT / "backend"

AUDIO_DIR = DEMO_ROOT / "audio"
ASSETS_DIR = DEMO_ROOT / "assets"
REC_DIR = DEMO_ROOT / "recordings"
SHOT_DIR = DEMO_ROOT / "screenshots"
FINAL_DIR = DEMO_ROOT / "final"

FRONTEND_URL = os.environ.get("R2S_DEMO_FRONTEND_URL", "http://localhost:5173")

sys.path.insert(0, str(SCRIPT_DIR))
from narration_scripts import BRAND_NAME, get_scenes

sys.path.insert(0, str(BACKEND_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
import django

django.setup()

from apps.accounts.models import TenantMembership, User
from apps.attendance.models import AttendanceLog, AttendanceRegularization, EmployeeShiftAssignment, Holiday, Shift
from apps.audit.models import AuditLog
from apps.employees.models import Department, Designation, Employee
from apps.enterprise.models import Announcement, Asset, CompanyPolicy, ExitRequest
from apps.leaves.models import CompOffRequest, LeaveBalance, LeaveRequest, LeaveType
from apps.operations.models import (
    AppraisalCycle,
    CandidateApplication,
    CandidateOffer,
    EmployeeGoal,
    ExpenseClaim,
    JobPosting,
    PerformanceReview,
    Workflow,
    WorkflowApproval,
    WorkflowStep,
)
from apps.core.models import StatutoryConfiguration
from apps.enablement.models import EmployeeTraining, HRLetterRequest, TrainingCourse
from apps.payroll.models import EmployeeCompensation, EmployeeLoan, PayrollRun, RoleCompensationTemplate, TaxDeclaration
from apps.payroll.services import PayrollService
from apps.permissions.models import Role, UserRole
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import Invoice, Subscription, SubscriptionPlan
from apps.tenants.models import Branch, Tenant
from apps.tenants.services import TenantRegistrationService
from common.tenant_context import platform_unscoped_context, tenant_context


def get_duration(ffmpeg_exe: str, path: Path) -> float:
    proc = subprocess.run([ffmpeg_exe, "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr)
    if not m:
        return 10.0
    h, mn, sc = m.groups()
    return int(h) * 3600 + int(mn) * 60 + float(sc)


def write_brand_card_html(filename: Path, mode: str, logo_data_uri: str):
    is_open = mode == "opening"
    headline = f"{BRAND_NAME} HR"
    subtitle = (
        "Human Resource Management Platform"
        if is_open
        else "One Platform. Every People Process."
    )
    tagline = (
        "A Smarter Way to Manage Your Workforce."
        if is_open
        else "Simplify HR. Empower People. Accelerate Growth."
    )
    pills = (
        ["Core HR & Org Chart", "Attendance & Shift Roster", "Indian Payroll & Statutory", "ESS & Multi-Level Workflows"]
        if is_open
        else ["Employee Management", "Attendance & Leave", "Payroll & Compliance", "Workforce Analytics"]
    )
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1920px; height: 1080px; overflow: hidden;
    font-family: "Inter", "Segoe UI", Arial, sans-serif;
    background:
      radial-gradient(circle at 82% 20%, rgba(61, 210, 204, 0.24) 0%, transparent 45%),
      radial-gradient(circle at 18% 82%, rgba(37, 99, 235, 0.26) 0%, transparent 48%),
      linear-gradient(135deg, #0b1c2c 0%, #122d42 52%, #163750 100%);
    color: #f8fafc;
    display: flex; align-items: center; justify-content: center;
  }}
  .card {{
    text-align: center;
    max-width: 1180px;
    padding: 64px 72px;
    border-radius: 28px;
    background: rgba(15, 23, 42, 0.42);
    border: 1.5px solid rgba(61, 210, 204, 0.38);
    box-shadow: 0 32px 80px rgba(0, 0, 0, 0.45);
    animation: fadeUp 1.1s ease-out forwards;
  }}
  @keyframes fadeUp {{
    0% {{ opacity: 0; transform: translateY(26px) scale(0.98); }}
    100% {{ opacity: 1; transform: translateY(0) scale(1); }}
  }}
  .logo-box {{
    width: 136px; height: 84px;
    margin: 0 auto 28px;
    border-radius: 16px;
    background: #ffffff;
    padding: 12px 18px;
    display: flex; align-items: center; justify-content: center;
    box-shadow: 0 12px 30px rgba(0, 0, 0, 0.3);
  }}
  .logo-box img {{ width: 100%; height: 100%; object-fit: contain; }}
  h1 {{
    font-size: 74px; font-weight: 800; letter-spacing: -0.02em;
    background: linear-gradient(90deg, #ffffff 15%, #3dd2cc 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    margin-bottom: 14px;
  }}
  h2 {{
    font-size: 34px; font-weight: 600; color: #e2e8f0; margin-bottom: 18px;
  }}
  p.tagline {{
    font-size: 24px; color: #3dd2cc; font-weight: 500; margin-bottom: 34px;
  }}
  .pills {{
    display: flex; justify-content: center; flex-wrap: wrap; gap: 14px; margin-bottom: 38px;
  }}
  .pill {{
    padding: 10px 22px; border-radius: 999px; font-size: 16px; font-weight: 600;
    background: rgba(61, 210, 204, 0.14);
    border: 1px solid rgba(61, 210, 204, 0.45);
    color: #e2e8f0;
  }}
  .vendor {{
    display: inline-block;
    padding-top: 22px;
    border-top: 1px solid rgba(255, 255, 255, 0.16);
    font-size: 20px; color: #cbd5e1; letter-spacing: 0.04em;
  }}
  .vendor strong {{ color: #3dd2cc; }}
</style>
</head>
<body>
  <div class="card">
    <div class="logo-box"><img src="{logo_data_uri}" alt="{BRAND_NAME}" /></div>
    <h1>{headline}</h1>
    <h2>{subtitle}</h2>
    <p class="tagline">{tagline}</p>
    <div class="pills">
      {''.join(f'<span class="pill">{p}</span>' for p in pills)}
    </div>
    <div class="vendor">A Product by <strong>R2 Tech Solutions</strong></div>
  </div>
</body>
</html>"""
    filename.write_text(html, encoding="utf-8")


OVERLAY_INIT_JS = """
(() => {
  const ensureOverlay = () => {
    if (!document.body) return;
    let box = document.getElementById('r2s-demo-lower-third');
    if (!box) {
      box = document.createElement('div');
      box.id = 'r2s-demo-lower-third';
      box.style.cssText = [
        'position: fixed',
        'left: 28px',
        'bottom: 22px',
        'z-index: 99999',
        'max-width: 720px',
        'background: rgba(18, 45, 66, 0.92)',
        'color: #f8fafc',
        'border-left: 5px solid #3DD2CC',
        'border-radius: 10px',
        'padding: 12px 20px',
        'box-shadow: 0 12px 32px rgba(15, 23, 42, 0.32)',
        'font-family: Inter, Segoe UI, sans-serif',
        'pointer-events: none',
        'display: none',
      ].join(';');
      box.innerHTML = '<div id="r2s-lt-title" style="font-size:14px;font-weight:700;color:#3DD2CC;margin-bottom:3px;letter-spacing:0.02em;"></div><div id="r2s-lt-sub" style="font-size:14px;line-height:1.38;color:#e2e8f0;"></div>';
      document.body.appendChild(box);
    }
    try {
      const saved = sessionStorage.getItem('__r2s_lt');
      if (saved) {
        const { t, s, show } = JSON.parse(saved);
        if (show) {
          document.getElementById('r2s-lt-title').textContent = t || '';
          document.getElementById('r2s-lt-sub').textContent = s || '';
          box.style.display = 'block';
        } else {
          box.style.display = 'none';
        }
      }
    } catch {}
  };
  window.__r2sSetLowerThird = (t, s, show = true) => {
    try { sessionStorage.setItem('__r2s_lt', JSON.stringify({ t, s, show })); } catch {}
    ensureOverlay();
  };
  window.__r2sHighlightSelector = (selector) => {
    try {
      const el = document.querySelector(selector);
      if (!el) return;
      el.scrollIntoView({ behavior: 'smooth', block: 'center' });
      const prevOutline = el.style.outline;
      const prevShadow = el.style.boxShadow;
      el.style.outline = '3px solid #3DD2CC';
      el.style.boxShadow = '0 0 0 6px rgba(61, 210, 204, 0.25)';
      setTimeout(() => {
        el.style.outline = prevOutline;
        el.style.boxShadow = prevShadow;
      }, 2400);
    } catch {}
  };
  document.addEventListener('DOMContentLoaded', ensureOverlay);
  setInterval(ensureOverlay, 250);
})();
"""


def setup_isolated_demo_tenant():
    seed_rbac_defaults()
    suffix = uuid.uuid4().hex[:6]
    sa = User.objects.filter(is_super_admin=True).first()
    plan = SubscriptionPlan.objects.filter(plan_code="ENTERPRISE", is_active=True).first()
    if not plan:
        plan = SubscriptionPlan.objects.create(
            plan_name="Enterprise Suite",
            plan_code=f"ENT_DEM_{suffix.upper()}",
            monthly_price_per_employee=Decimal("175.00"),
            annual_price_per_employee=Decimal("150.00"),
            minimum_employee_count=10,
            maximum_employee_count=5000,
            enabled_modules=[
                "CORE_HR", "ATTENDANCE", "LEAVE", "PAYROLL", "DOCUMENTS",
                "RECRUITMENT", "PERFORMANCE", "EXPENSES", "REPORTS",
                "ASSETS", "OFFBOARDING", "LEARNING",
            ],
        )

    admin_email = f"ananya.nair.{suffix}@northstardemo.example"
    admin_pwd = "DemoSecure@2026!"
    ess_email = f"divya.menon.{suffix}@northstardemo.example"
    ess_pwd = "EssDemo@2026!"

    reg = TenantRegistrationService.register_customer(
        company_data={
            "company_name": f"Northstar Dynamics Pvt Ltd ({suffix})",
            "legal_company_name": "Northstar Dynamics Private Limited",
            "company_email": f"hr.{suffix}@northstardemo.example",
            "company_phone": "+91 90000 10100",
            "registered_address": "Level 8, Orion Business Park, Outer Ring Road",
            "city": "Bengaluru",
            "state": "Karnataka",
            "country": "India",
            "pincode": "560103",
        },
        admin_data={
            "first_name": "Ananya",
            "last_name": "Nair",
            "email": admin_email,
            "phone": "+91 90000 10101",
            "password": admin_pwd,
        },
        plan_id=plan.id,
        employee_limit=250,
        activate_immediately=True,
        performed_by=sa,
    )
    tenant = reg["tenant"]
    admin_user = reg["admin_user"]

    with tenant_context(tenant.id):
        branch_blr, _ = Branch.objects.get_or_create(
            tenant=tenant, name="Bengaluru HQ", code="BLR-HQ",
            defaults={"city": "Bengaluru", "state": "Karnataka", "country": "India", "is_head_office": True},
        )
        branch_mum = Branch.objects.create(
            tenant=tenant, name="Mumbai Regional Office", code="MUM-01",
            city="Mumbai", state="Maharashtra", country="India",
        )
        dept_eng = Department.objects.create(tenant=tenant, name="Engineering", code="DEP_0001")
        dept_fin = Department.objects.create(tenant=tenant, name="Finance & Operations", code="DEP_0002")
        dept_des = Department.objects.create(tenant=tenant, name="Product Design", code="DEP_0003")

        des_lead = Designation.objects.create(tenant=tenant, title="Engineering Manager", code="DES_0001", level="M2", department=dept_eng)
        des_sr = Designation.objects.create(tenant=tenant, title="Senior Software Engineer", code="DES_0002", level="L4", department=dept_eng)
        des_des = Designation.objects.create(tenant=tenant, title="Senior Product Designer", code="DES_0003", level="L4", department=dept_des)

        ess_user = User.objects.create_user(
            email=ess_email, password=ess_pwd, first_name="Divya", last_name="Menon",
            phone="+91 90000 10104", is_super_admin=False, is_active=True, email_verified=True, status=User.Status.ACTIVE,
        )
        TenantMembership.objects.create(user=ess_user, tenant=tenant, is_default=True, is_active=True)
        UserRole.objects.create(tenant=tenant, user=ess_user, role=Role.objects.get(tenant=None, code="EMPLOYEE"))

        kabir = Employee.objects.create(
            tenant=tenant, employee_code="EMP-1001", first_name="Kabir", last_name="Mehta",
            email=f"kabir.mehta.{suffix}@northstardemo.example", phone="+91 90000 10102",
            gender="Male", branch=branch_blr, department=dept_eng, designation=des_lead,
            employment_status=Employee.EmploymentStatus.ACTIVE, employment_type=Employee.EmploymentType.FULL_TIME,
            date_of_joining=date(2024, 6, 10),
        )
        divya = Employee.objects.create(
            tenant=tenant, user=ess_user, employee_code="EMP-1002", first_name="Divya", last_name="Menon",
            email=ess_email, phone="+91 90000 10104",
            gender="Female", branch=branch_blr, department=dept_des, designation=des_des, reporting_manager=kabir,
            employment_status=Employee.EmploymentStatus.ACTIVE, employment_type=Employee.EmploymentType.FULL_TIME,
            date_of_joining=date(2025, 2, 1),
        )
        vikram = Employee.objects.create(
            tenant=tenant, employee_code="EMP-1003", first_name="Vikram", last_name="Rao",
            email=f"vikram.rao.{suffix}@northstardemo.example", phone="+91 90000 10105",
            gender="Male", branch=branch_mum, department=dept_fin, designation=des_sr, reporting_manager=kabir,
            employment_status=Employee.EmploymentStatus.ACTIVE, employment_type=Employee.EmploymentType.FULL_TIME,
            date_of_joining=date(2025, 8, 15),
        )

        # Role Compensation Band & Recruitment data
        RoleCompensationTemplate.objects.create(
            tenant=tenant, designation=des_sr,
            ctc_annual=Decimal("1200000.00"), basic_monthly=Decimal("50000.00"),
            hra_monthly=Decimal("20000.00"), conveyance_monthly=Decimal("1600.00"),
            special_allowance_monthly=Decimal("28400.00"), variable_pay_annual=Decimal("100000.00"),
            work_state="Karnataka", tax_regime="New",
        )
        job = JobPosting.objects.create(
            tenant=tenant, title="Full Stack Engineer", code="JO_10001", department=dept_eng,
            designation=des_sr, location="Bengaluru (Hybrid)", openings_count=2,
            description="Design and build multi-tenant Django REST APIs and responsive React TypeScript interfaces.",
            posted_by=admin_user,
        )
        CandidateApplication.objects.create(
            tenant=tenant, job_posting=job, full_name="Meera Krishnan",
            email=f"meera.k.{suffix}@candidate.example", phone="+91 90000 10108",
            gender="Female", experience_years=Decimal("4.5"), stage=CandidateApplication.Stage.INTERVIEW,
            interview_date=dj_tz.make_aware(datetime(2026, 12, 23, 11, 0)), interview_mode="Video",
            interview_panel=f"{kabir.full_name} ({kabir.employee_code})",
        )

        # Attendance & Shifts
        shift = Shift.objects.create(
            tenant=tenant, name="General Shift (09:30 - 18:30)", code="SH-GEN",
            start_time=dt_time(9, 30), end_time=dt_time(18, 30), grace_minutes=15, is_default=True,
        )
        for emp in (kabir, divya, vikram):
            EmployeeShiftAssignment.objects.create(tenant=tenant, employee=emp, shift=shift, effective_from=date(2026, 1, 1))
            AttendanceLog.objects.create(
                tenant=tenant, employee=emp, attendance_date=date.today() - timedelta(days=1),
                shift=shift, status=AttendanceLog.Status.PRESENT, work_hours=Decimal("8.50"), source=AttendanceLog.Source.WEB,
            )
        Holiday.objects.create(tenant=tenant, name="Republic Day", date=date(2026, 1, 26), holiday_type=Holiday.HolidayType.NATIONAL)
        Holiday.objects.create(tenant=tenant, name="Independence Day", date=date(2026, 8, 15), holiday_type=Holiday.HolidayType.NATIONAL)
        AttendanceRegularization.objects.create(
            tenant=tenant, employee=divya, attendance_date=date.today() - timedelta(days=2),
            requested_check_in=dj_tz.make_aware(datetime.combine(date.today() - timedelta(days=2), dt_time(9, 30))),
            requested_check_out=dj_tz.make_aware(datetime.combine(date.today() - timedelta(days=2), dt_time(18, 30))),
            reason="Client workshop travel in morning",
        )

        # Leaves
        cl = LeaveType.objects.create(tenant=tenant, name="Casual Leave", code="CL", annual_quota=Decimal("12.00"))
        sl = LeaveType.objects.create(tenant=tenant, name="Sick Leave", code="SL", annual_quota=Decimal("10.00"))
        for emp in (kabir, divya, vikram):
            LeaveBalance.objects.create(tenant=tenant, employee=emp, leave_type=cl, year=date.today().year, allocated=Decimal("12.00"))
            LeaveBalance.objects.create(tenant=tenant, employee=emp, leave_type=sl, year=date.today().year, allocated=Decimal("10.00"))
        LeaveRequest.objects.create(
            tenant=tenant, employee=divya, leave_type=cl,
            start_date=date.today() + timedelta(days=5), end_date=date.today() + timedelta(days=6),
            total_days=Decimal("2.00"), reason="Family function in Kochi",
        )
        CompOffRequest.objects.create(
            tenant=tenant, employee=kabir, worked_date=date.today() - timedelta(days=7),
            hours_worked=Decimal("8.00"), days_credited=Decimal("1.00"), reason="Production weekend release support",
        )

        # Indian Payroll & Statutory + Loan + Run
        PayrollService.seed_indian_statutory_defaults(tenant)
        for emp, gross in [(kabir, Decimal("120000.00")), (divya, Decimal("85000.00")), (vikram, Decimal("75000.00"))]:
            basic = (gross * Decimal("0.50")).quantize(Decimal("0.01"))
            hra = (gross * Decimal("0.20")).quantize(Decimal("0.01"))
            spec = gross - basic - hra
            EmployeeCompensation.objects.create(
                tenant=tenant, employee=emp, ctc_annual=gross * Decimal("12"),
                basic_monthly=basic, hra_monthly=hra, special_allowance_monthly=spec,
                effective_from=date(2026, 4, 1), work_state="Karnataka",
            )
            TaxDeclaration.objects.create(
                tenant=tenant, employee=emp, financial_year="2026-2027", section_80c=Decimal("150000.00"),
            )
        EmployeeLoan.objects.create(
            tenant=tenant, loan_number="LN-DEMO-001", employee=vikram, loan_type=EmployeeLoan.LoanType.PERSONAL_LOAN,
            principal_amount=Decimal("60000.00"), tenure_months=12, monthly_emi=Decimal("5000.00"),
            outstanding_balance=Decimal("60000.00"), start_deduction_date=date.today(),
            status=EmployeeLoan.Status.ACTIVE, approved_by=admin_user,
        )
        run = PayrollService.process_payroll(
            tenant=tenant, month=date.today().month, year=date.today().year, performed_by=admin_user,
        )
        PayrollService.approve_payroll(tenant=tenant, run=run, approver=admin_user)

        # HR Letter (pre-issued so ESS employee can view & print letterhead cleanly)
        HRLetterRequest.objects.create(
            tenant=tenant, request_number="LTR-2026-001", employee=divya,
            letter_type="Bonafide", addressed_to="HDFC Bank, Koramangala Branch",
            purpose="Home loan verification",
            status="Issued",
            reviewed_by=admin_user,
            issued_date=date.today(),
            letter_content=(
                "Northstar Dynamics Private Limited\n"
                "Level 8, Orion Business Park, Outer Ring Road\n"
                f"Ref: LTR-2026-001 | Date: {date.today().isoformat()}\n\n"
                "HDFC Bank, Koramangala Branch,\n\n"
                "Subject: Bonafide\n\n"
                "This is to certify that Divya Menon (Employee Code: EMP-1002) "
                "is employed with Northstar Dynamics Pvt Ltd as Senior Product Designer in the Product Design department "
                "since 2025-02-01 (Employment Status: Active).\n\n"
                "This letter is issued upon the employee's request for: Home loan verification.\n\n"
                "For Northstar Dynamics Pvt Ltd,\n"
                "Authorized Signatory (HR Department)"
            ),
        )

        # Performance
        cyc = AppraisalCycle.objects.create(
            tenant=tenant, name="FY 2026-27 Annual Appraisal", financial_year="2026-2027",
            start_date=date(2026, 4, 1), end_date=date(2027, 3, 31),
        )
        EmployeeGoal.objects.create(
            tenant=tenant, cycle=cyc, employee=kabir, title="Deliver Zero-Downtime Cloud Migration",
            weightage=Decimal("40.00"), progress_percent=75, status=EmployeeGoal.Status.IN_PROGRESS,
        )
        EmployeeGoal.objects.create(
            tenant=tenant, cycle=cyc, employee=divya, title="Launch Responsive Design System v2",
            weightage=Decimal("35.00"), progress_percent=85, status=EmployeeGoal.Status.IN_PROGRESS,
        )
        PerformanceReview.objects.create(tenant=tenant, cycle=cyc, employee=kabir, self_rating=Decimal("4.5"))

        # Expenses, Assets, LMS, Offboarding, Announcements & Workflows
        ExpenseClaim.objects.create(
            tenant=tenant, employee=kabir, title="Bengaluru to Mumbai Client Visit Airfare",
            category=ExpenseClaim.Category.TRAVEL, expense_date=date.today() - timedelta(days=3),
            amount=Decimal("12450.00"), status=ExpenseClaim.Status.PENDING,
        )
        Asset.objects.create(
            tenant=tenant, asset_tag="IT-LAP-101", name="Apple MacBook Pro 14",
            category=Asset.Category.LAPTOP, make="Apple", model_name="MacBook Pro 14 M3",
            serial_number="C02DEMO101", assigned_to=divya, assigned_date=date(2025, 2, 1), status=Asset.Status.ASSIGNED,
        )
        course = TrainingCourse.objects.create(
            tenant=tenant, code="LMS-SEC-01", title="Information Security & Data Privacy",
            category="Compliance", duration_hours=Decimal("4.0"), is_mandatory=True,
        )
        EmployeeTraining.objects.create(
            tenant=tenant, course=course, employee=divya, status="Completed",
            progress_percent=100, certificate_number="R2S-CERT-2026-01",
        )
        Announcement.objects.create(
            tenant=tenant, title="FY 2026-27 Performance Check-In Open",
            content="Please update your Q3 goal progress before Friday.", priority=Announcement.Priority.IMPORTANT,
            published_by=admin_user,
        )
        CompanyPolicy.objects.create(
            tenant=tenant, title="Remote & Hybrid Work Policy", code="POL-HYB-01",
            version="2.0", content="Guidelines for hybrid work schedules and core hours.",
        )
        wf = Workflow.objects.create(
            tenant=tenant, name="High-Value Expense Approval", module="Expense",
            min_amount=Decimal("5000.00"),
        )
        WorkflowStep.objects.create(tenant=tenant, workflow=wf, step_order=1, approver_role_code="REPORTING_MANAGER", approver_label="Manager Review")
        WorkflowStep.objects.create(tenant=tenant, workflow=wf, step_order=2, approver_role_code="FINANCE_USER", approver_label="Finance Sign-Off")
        WorkflowApproval.objects.create(
            tenant=tenant, workflow=wf, module="Expense", record_reference="EXP-1001",
            employee=kabir, amount=Decimal("12450.00"), summary="Travel reimbursement pending manager & finance sign-off",
            requested_by=admin_user,
        )

    return {
        "tenant": tenant,
        "admin_email": admin_email,
        "admin_pwd": admin_pwd,
        "ess_email": ess_email,
        "ess_pwd": ess_pwd,
    }


def cleanup_demo_tenant(tenant_id: int, emails: list[str]):
    with platform_unscoped_context():
        AuditLog.objects.filter(tenant_id=tenant_id).delete()
        WorkflowApproval.unscoped_objects.filter(tenant_id=tenant_id).delete()
        WorkflowStep.unscoped_objects.filter(tenant_id=tenant_id).delete()
        Workflow.unscoped_objects.filter(tenant_id=tenant_id).delete()
        EmployeeTraining.unscoped_objects.filter(tenant_id=tenant_id).delete()
        TrainingCourse.unscoped_objects.filter(tenant_id=tenant_id).delete()
        HRLetterRequest.unscoped_objects.filter(tenant_id=tenant_id).delete()
        ExitRequest.unscoped_objects.filter(tenant_id=tenant_id).delete()
        Asset.unscoped_objects.filter(tenant_id=tenant_id).delete()
        Announcement.unscoped_objects.filter(tenant_id=tenant_id).delete()
        CompanyPolicy.unscoped_objects.filter(tenant_id=tenant_id).delete()
        ExpenseClaim.unscoped_objects.filter(tenant_id=tenant_id).delete()
        PerformanceReview.unscoped_objects.filter(tenant_id=tenant_id).delete()
        EmployeeGoal.unscoped_objects.filter(tenant_id=tenant_id).delete()
        AppraisalCycle.unscoped_objects.filter(tenant_id=tenant_id).delete()
        CandidateOffer.unscoped_objects.filter(tenant_id=tenant_id).delete()
        RoleCompensationTemplate.unscoped_objects.filter(tenant_id=tenant_id).delete()
        CandidateApplication.unscoped_objects.filter(tenant_id=tenant_id).delete()
        JobPosting.unscoped_objects.filter(tenant_id=tenant_id).delete()
        PayrollRun.unscoped_objects.filter(tenant_id=tenant_id).delete()
        EmployeeLoan.unscoped_objects.filter(tenant_id=tenant_id).delete()
        TaxDeclaration.unscoped_objects.filter(tenant_id=tenant_id).delete()
        EmployeeCompensation.unscoped_objects.filter(tenant_id=tenant_id).delete()
        StatutoryConfiguration.unscoped_objects.filter(tenant_id=tenant_id).delete()
        LeaveRequest.unscoped_objects.filter(tenant_id=tenant_id).delete()
        CompOffRequest.unscoped_objects.filter(tenant_id=tenant_id).delete()
        LeaveBalance.unscoped_objects.filter(tenant_id=tenant_id).delete()
        LeaveType.unscoped_objects.filter(tenant_id=tenant_id).delete()
        AttendanceRegularization.unscoped_objects.filter(tenant_id=tenant_id).delete()
        AttendanceLog.unscoped_objects.filter(tenant_id=tenant_id).delete()
        EmployeeShiftAssignment.unscoped_objects.filter(tenant_id=tenant_id).delete()
        Holiday.unscoped_objects.filter(tenant_id=tenant_id).delete()
        Shift.unscoped_objects.filter(tenant_id=tenant_id).delete()
        Invoice.objects.filter(tenant_id=tenant_id).delete()
        Subscription.objects.filter(tenant_id=tenant_id).delete()
        Employee.unscoped_objects.filter(tenant_id=tenant_id).delete()
        Designation.unscoped_objects.filter(tenant_id=tenant_id).delete()
        Department.unscoped_objects.filter(tenant_id=tenant_id).delete()
        Branch.unscoped_objects.filter(tenant_id=tenant_id).delete()
        TenantMembership.objects.filter(tenant_id=tenant_id).delete()
        Tenant.objects.filter(pk=tenant_id).delete()
        User.objects.filter(email__in=emails).delete()


def set_caption(page, title: str, subtitle: str, show: bool = True):
    page.evaluate(
        "([t, s, sh]) => window.__r2sSetLowerThird && window.__r2sSetLowerThird(t, s, sh)",
        [title, subtitle, show],
    )


def highlight(page, selector: str):
    page.evaluate(
        "(sel) => window.__r2sHighlightSelector && window.__r2sHighlightSelector(sel)",
        selector,
    )


def nav_sidebar(page, href: str):
    page.locator("aside.r2s-sidebar").hover()
    page.wait_for_timeout(250)
    link = page.locator(f'a[href="{href}"]').first
    if link.count() > 0:
        link.scroll_into_view_if_needed()
        link.click()
        page.wait_for_url(f"**{href}*", timeout=12000)
    else:
        page.goto(f"{FRONTEND_URL}{href}", wait_until="networkidle")
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(650)


def record_scene_video(playwright, scene: dict, target_dur: float, action_fn, shot_path: Path, rec_path: Path, ffmpeg_exe: str, storage_state=None):
    tmp_dir = REC_DIR / f"_tmp_{scene['id']}"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True)

    browser = playwright.chromium.launch(channel="msedge", headless=True)
    ctx_kwargs = {
        "viewport": {"width": 1920, "height": 1080},
        "record_video_dir": str(tmp_dir),
        "record_video_size": {"width": 1920, "height": 1080},
    }
    if storage_state:
        ctx_kwargs["storage_state"] = storage_state

    context = browser.new_context(**ctx_kwargs)
    context.add_init_script(OVERLAY_INIT_JS)
    page = context.new_page()
    t0 = time.monotonic()

    action_fn(page, context)

    # Save screenshot before final pad
    page.screenshot(path=str(shot_path), full_page=False)

    elapsed = time.monotonic() - t0
    if elapsed < target_dur:
        page.wait_for_timeout(int((target_dur - elapsed) * 1000))

    raw_webm = Path(page.video.path())
    saved_state = context.storage_state() if storage_state is None and scene["id"] == "02" else None
    context.close()
    browser.close()

    # Keep clean copy of raw recording in recordings/
    shutil.copy2(raw_webm, rec_path)
    shutil.rmtree(tmp_dir, ignore_errors=True)

    # Normalize segment to exact 1920x1080 30fps matching target_dur
    norm_mp4 = REC_DIR / f"norm_{scene['id']}.mp4"
    raw_dur = get_duration(ffmpeg_exe, rec_path)
    extra_pad = max(0.0, target_dur - raw_dur)
    vf = f"scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30"
    if extra_pad > 0.05:
        vf += f",tpad=stop_mode=clone:stop_duration={extra_pad:.3f}"
    subprocess.run(
        [
            ffmpeg_exe, "-y", "-i", str(rec_path),
            "-vf", vf,
            "-t", f"{target_dur:.3f}",
            "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
            str(norm_mp4),
        ],
        capture_output=True,
        check=True,
    )
    return norm_mp4, saved_state


def main():
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    for d in (ASSETS_DIR, REC_DIR, SHOT_DIR, FINAL_DIR):
        d.mkdir(parents=True, exist_ok=True)

    audio_meta = json.loads((AUDIO_DIR / "audio_manifest.json").read_text(encoding="utf-8"))
    audio_by_id = {s["id"]: s for s in audio_meta["scenes"]}
    scenes = get_scenes()

    # Build Opening & Closing HTML Brand Cards
    svg_bytes = (ASSETS_DIR / "r2s-wordmark.svg").read_bytes()
    import base64
    logo_uri = "data:image/svg+xml;base64," + base64.b64encode(svg_bytes).decode("ascii")
    open_html = ASSETS_DIR / "opening_card.html"
    close_html = ASSETS_DIR / "closing_card.html"
    write_brand_card_html(open_html, "opening", logo_uri)
    write_brand_card_html(close_html, "closing", logo_uri)

    # Clean up any leftover demo tenant/users before starting
    for old_t in Tenant.objects.filter(company_name__startswith="Northstar Dynamics Pvt Ltd"):
        cleanup_demo_tenant(old_t.id, [])
    User.objects.filter(email__endswith="@northstardemo.example").delete()

    demo = setup_isolated_demo_tenant()
    print(f"[DEMO TENANT] Provisioned {demo['tenant'].tenant_code}")

    norm_segments = []
    audio_offsets = []
    cursor_time = 0.0

    try:
        with sync_playwright() as p:
            admin_state = None
            ess_state = None

            def act_01(pg, ctx):
                pg.goto(open_html.as_uri(), wait_until="load")
                pg.wait_for_timeout(4500)

            def act_02(pg, ctx):
                pg.goto(f"{FRONTEND_URL}/login", wait_until="networkidle")
                set_caption(pg, scenes[1]["caption_title"], scenes[1]["caption_text"], True)
                pg.fill('input[type="email"]', demo["admin_email"])
                pg.fill('input[type="password"]', demo["admin_pwd"])
                pg.click('button[type="submit"]')
                pg.wait_for_url("**/company/dashboard", timeout=15000)
                pg.wait_for_timeout(1800)
                highlight(pg, ".r2s-stat-card")
                pg.wait_for_timeout(2000)
                pg.evaluate("window.scrollBy({top: 220, behavior: 'smooth'})")
                pg.wait_for_timeout(1800)

            def act_03(pg, ctx):
                pg.goto(f"{FRONTEND_URL}/company/dashboard", wait_until="networkidle")
                set_caption(pg, scenes[2]["caption_title"], scenes[2]["caption_text"], True)
                nav_sidebar(pg, "/company/organization")
                dept_inp = pg.locator('input[placeholder*="Engineering"]')
                dept_inp.click()
                dept_inp.type("Customer Success", delay=40)
                pg.locator("form").nth(0).locator('button[type="submit"]').click()
                pg.wait_for_timeout(1400)
                nav_sidebar(pg, "/company/org-chart")
                pg.wait_for_timeout(2500)
                nav_sidebar(pg, "/company/profile")
                pg.wait_for_timeout(1800)

            def act_04(pg, ctx):
                pg.goto(f"{FRONTEND_URL}/company/employees", wait_until="networkidle")
                set_caption(pg, scenes[3]["caption_title"], scenes[3]["caption_text"], True)
                pg.wait_for_timeout(1500)
                pg.get_by_role("link", name="Divya Menon").first.click()
                pg.wait_for_url("**/company/employees/*", timeout=10000)
                pg.wait_for_timeout(1800)
                for tab_label in ("Personal & Emergency", "Statutory & Bank", "Onboarding", "Documents & Lifecycle"):
                    btn = pg.locator("button.nav-link", has_text=tab_label).first
                    if btn.count() > 0:
                        btn.click()
                        pg.wait_for_timeout(1900)

            def act_05(pg, ctx):
                pg.goto(f"{FRONTEND_URL}/company/recruitment/jobs", wait_until="networkidle")
                set_caption(pg, scenes[4]["caption_title"], scenes[4]["caption_text"], True)
                pg.wait_for_timeout(2000)
                nav_sidebar(pg, "/company/recruitment/tracking")
                pg.wait_for_timeout(2200)
                bands_btn = pg.get_by_role("button", name="Role Salary Bands").first
                if bands_btn.count() > 0:
                    bands_btn.click()
                    pg.wait_for_timeout(2200)
                    bands_btn.click()
                    pg.wait_for_timeout(600)
                offer_btn = pg.get_by_role("button", name="Release Offer").first
                if offer_btn.count() > 0:
                    offer_btn.click()
                    pg.wait_for_timeout(3200)

            def act_06(pg, ctx):
                pg.goto(f"{FRONTEND_URL}/company/attendance", wait_until="networkidle")
                set_caption(pg, scenes[5]["caption_title"], scenes[5]["caption_text"], True)
                pg.wait_for_timeout(2500)
                nav_sidebar(pg, "/company/shift-roster")
                pg.wait_for_timeout(2600)
                nav_sidebar(pg, "/company/timesheets")
                pg.wait_for_timeout(2600)

            def act_07(pg, ctx):
                pg.goto(f"{FRONTEND_URL}/company/leaves", wait_until="networkidle")
                set_caption(pg, scenes[6]["caption_title"], scenes[6]["caption_text"], True)
                pg.wait_for_timeout(2500)
                pg.evaluate("window.scrollBy({top: 320, behavior: 'smooth'})")
                pg.wait_for_timeout(2800)

            def act_08(pg, ctx):
                pg.goto(f"{FRONTEND_URL}/company/payroll/statutory", wait_until="networkidle")
                set_caption(pg, scenes[7]["caption_title"], scenes[7]["caption_text"], True)
                pg.wait_for_timeout(2400)
                nav_sidebar(pg, "/company/payroll/compensation")
                pg.wait_for_timeout(2400)
                nav_sidebar(pg, "/company/payroll/loans")
                pg.wait_for_timeout(2200)
                nav_sidebar(pg, "/company/payroll")
                pg.wait_for_timeout(2400)
                ps_btn = pg.get_by_role("button", name="Payslip").first
                if ps_btn.count() > 0:
                    ps_btn.click()
                    pg.wait_for_timeout(2600)
                    close_ps = pg.locator('button[aria-label="Close payslip"]')
                    if close_ps.count() > 0:
                        close_ps.click()

            def act_09(pg, ctx):
                # Open ESS experience as Divya Menon in separate clean context
                pg.goto(f"{FRONTEND_URL}/login", wait_until="networkidle")
                set_caption(pg, scenes[8]["caption_title"], scenes[8]["caption_text"], True)
                pg.evaluate("localStorage.clear()")
                pg.goto(f"{FRONTEND_URL}/login", wait_until="networkidle")
                pg.fill('input[type="email"]', demo["ess_email"])
                pg.fill('input[type="password"]', demo["ess_pwd"])
                pg.click('button[type="submit"]')
                pg.wait_for_url("**/company/dashboard", timeout=15000)
                nav_sidebar(pg, "/company/my-profile")
                pg.wait_for_timeout(2200)
                nav_sidebar(pg, "/company/my-payslips")
                pg.wait_for_timeout(2200)
                nav_sidebar(pg, "/company/hr-letters")
                pg.wait_for_timeout(1600)
                vp = pg.get_by_role("button", name="View / Print").first
                if vp.count() > 0:
                    vp.click()
                    pg.wait_for_timeout(2000)

            def act_10(pg, ctx):
                pg.goto(f"{FRONTEND_URL}/company/performance", wait_until="networkidle")
                set_caption(pg, scenes[9]["caption_title"], scenes[9]["caption_text"], True)
                pg.wait_for_timeout(2600)
                pg.evaluate("window.scrollBy({top: 260, behavior: 'smooth'})")
                pg.wait_for_timeout(2400)

            def act_11(pg, ctx):
                pg.goto(f"{FRONTEND_URL}/company/expenses", wait_until="networkidle")
                set_caption(pg, scenes[10]["caption_title"], scenes[10]["caption_text"], True)
                pg.wait_for_timeout(2200)
                nav_sidebar(pg, "/company/assets")
                pg.wait_for_timeout(2200)
                nav_sidebar(pg, "/company/training")
                pg.wait_for_timeout(2200)
                nav_sidebar(pg, "/company/offboarding")
                pg.wait_for_timeout(2400)

            def act_12(pg, ctx):
                pg.goto(f"{FRONTEND_URL}/company/reports", wait_until="networkidle")
                set_caption(pg, scenes[11]["caption_title"], scenes[11]["caption_text"], True)
                pg.wait_for_timeout(3000)
                pg.evaluate("window.scrollBy({top: 280, behavior: 'smooth'})")
                pg.wait_for_timeout(2400)

            def act_13(pg, ctx):
                pg.goto(f"{FRONTEND_URL}/company/roles", wait_until="networkidle")
                set_caption(pg, scenes[12]["caption_title"], scenes[12]["caption_text"], True)
                pg.wait_for_timeout(2400)
                nav_sidebar(pg, "/company/users")
                pg.wait_for_timeout(2200)
                nav_sidebar(pg, "/company/workflows")
                pg.wait_for_timeout(2400)

            def act_14(pg, ctx):
                pg.goto(close_html.as_uri(), wait_until="load")
                pg.wait_for_timeout(4500)

            scene_actions = {
                "01": act_01, "02": act_02, "03": act_03, "04": act_04,
                "05": act_05, "06": act_06, "07": act_07, "08": act_08,
                "09": act_09, "10": act_10, "11": act_11, "12": act_12,
                "13": act_13, "14": act_14,
            }

            for sc in scenes:
                sid = sc["id"]
                a_meta = audio_by_id[sid]
                audio_dur = a_meta["duration_seconds"]
                # Add subtle breathing pause around every section
                scene_dur = max(audio_dur + 1.6, 8.0)

                shot_path = SHOT_DIR / f"scene_{sid}_{sc['slug']}.png"
                rec_path = REC_DIR / f"raw_{sid}_{sc['slug']}.webm"

                # Scene 09 logs in as ESS user; Scenes 10-13 use Admin state again!
                use_state = None
                if sid in ("03", "04", "05", "06", "07", "08", "10", "11", "12", "13"):
                    use_state = admin_state

                print(f"[CAPTURE] Scene {sid}: {sc['module']} (target {scene_dur:.1f}s)...")
                norm_mp4, captured_state = record_scene_video(
                    p, sc, scene_dur, scene_actions[sid], shot_path, rec_path, ffmpeg_exe, storage_state=use_state
                )
                if sid == "02" and captured_state:
                    admin_state = captured_state

                norm_segments.append(norm_mp4)
                audio_offsets.append(
                    {
                        "audio": str(AUDIO_DIR / a_meta["audio_file"]),
                        "start_sec": cursor_time + 0.75,
                    }
                )
                cursor_time += scene_dur

        # Assemble final Full HD 1920x1080 30 FPS MP4 with narration + soft corporate BGM
        concat_txt = REC_DIR / "concat_list.txt"
        concat_txt.write_text(
            "\n".join(f"file '{seg.as_posix()}'" for seg in norm_segments),
            encoding="utf-8",
        )
        silent_video = REC_DIR / "combined_silent_1080p30.mp4"
        subprocess.run(
            [
                ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                "-c", "copy", str(silent_video),
            ],
            capture_output=True,
            check=True,
        )

        total_video_dur = get_duration(ffmpeg_exe, silent_video)
        bgm_path = ASSETS_DIR / "corporate_bgm.mp3"

        cmd = [ffmpeg_exe, "-y", "-i", str(silent_video), "-i", str(bgm_path)]
        filter_parts = [f"[1:a]atrim=0:{total_video_dur:.2f},volume=0.07[bgm]"]
        voice_labels = []
        for idx, ao in enumerate(audio_offsets):
            cmd.extend(["-i", ao["audio"]])
            delay_ms = int(ao["start_sec"] * 1000)
            lbl = f"v{idx}"
            filter_parts.append(f"[{idx + 2}:a]adelay={delay_ms}|{delay_ms},volume=1.35[{lbl}]")
            voice_labels.append(f"[{lbl}]")

        filter_parts.append(f"{''.join(voice_labels)}amix=inputs={len(audio_offsets)}:normalize=0[narration]")
        filter_parts.append(f"[narration][bgm]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[aout]")

        final_mp4 = FINAL_DIR / f"{BRAND_NAME.lower()}_hr_product_demo.mp4"
        cmd.extend(
            [
                "-filter_complex", ";".join(filter_parts),
                "-map", "0:v", "-map", "[aout]",
                "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
                "-movflags", "+faststart",
                str(final_mp4),
            ]
        )
        print(f"[RENDER] Assembling final 1920x1080 MP4 -> {final_mp4} ({total_video_dur:.1f}s)...")
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"Final FFmpeg mux failed:\n{proc.stderr}")

        # Clean up temporary norm segments while retaining raw recordings + final MP4
        for seg in norm_segments:
            seg.unlink(missing_ok=True)
        concat_txt.unlink(missing_ok=True)
        silent_video.unlink(missing_ok=True)

        print(f"[SUCCESS] Final Full HD Demo Video ready: {final_mp4} ({total_video_dur/60:.2f} min)")
    finally:
        cleanup_demo_tenant(demo["tenant"].id, [demo["admin_email"], demo["ess_email"]])
        print(f"[CLEAN] Removed isolated demo tenant {demo['tenant'].tenant_code}")


if __name__ == "__main__":
    main()
