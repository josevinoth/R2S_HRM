"""
Idempotent Django management command to create and persist the fictional
MedAxis Healthcare Solutions Pvt. Ltd. (Chennai, Tamil Nadu) demo company
and full multi-module HRMS dataset inside the isolated MedAxis tenant.

Usage:
    python manage.py seed_medaxis_demo
    MEDAXIS_DEMO_PASSWORD="<dev-password>" python manage.py seed_medaxis_demo
"""

from datetime import date, datetime, time as dt_time, timedelta
from decimal import Decimal
import io
import os
import uuid

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from apps.accounts.models import AccountToken, TenantMembership, User
from apps.attendance.models import AttendanceLog, EmployeeShiftAssignment, Holiday, Shift
from apps.core.models import StatutoryConfiguration
from apps.employees.models import Department, Designation, Employee, EmployeeDocument
from apps.employees.services import EmployeeService
from apps.enablement.models import EmployeeTraining, HRLetterRequest, TrainingCourse
from apps.enterprise.models import Announcement, Asset, CompanyPolicy
from apps.leaves.models import LeaveBalance, LeaveRequest, LeaveType
from apps.leaves.services import LeaveService
from apps.operations.models import (
    AppraisalCycle,
    CandidateApplication,
    CandidateOffer,
    CandidateStageHistory,
    EmployeeGoal,
    ExpenseClaim,
    JobPosting,
    PerformanceReview,
    Workflow,
    WorkflowStep,
)
from apps.payroll.models import (
    EmployeeCompensation,
    PayrollRun,
    Payslip,
    RoleCompensationTemplate,
    TaxDeclaration,
)
from apps.payroll.services import PayrollService
from apps.permissions.models import Role, UserRole
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import Subscription, SubscriptionPlan
from apps.tenants.models import Branch, Tenant
from apps.tenants.services import TenantRegistrationService
from common.tenant_context import tenant_context

MEDAXIS_COMPANY_NAME = "MedAxis Healthcare Solutions Pvt. Ltd."
MEDAXIS_EMAIL_DOMAIN = "medaxisdemo.example"
MEDAXIS_COMPANY_EMAIL = f"hr@{MEDAXIS_EMAIL_DOMAIN}"

INITIAL_EMPLOYEES = [
    ("EMP-0001", "Arjun", "Mehta", "CEO", "Management", None, "Male", date(1979, 4, 12), date(2024, 4, 1), "COMPANY_ADMIN", Decimal("3600000.00")),
    ("EMP-0002", "Priya", "Nair", "CTO", "IT", "EMP-0001", "Female", date(1983, 8, 19), date(2024, 5, 1), "DEPARTMENT_MANAGER", Decimal("2800000.00")),
    ("EMP-0003", "Rahul", "Kapoor", "CFO", "Finance", "EMP-0001", "Male", date(1981, 11, 5), date(2024, 5, 15), "FINANCE_USER", Decimal("2700000.00")),
    ("EMP-0004", "Ananya", "Sharma", "HR Manager", "Human Resources", "EMP-0001", "Female", date(1986, 2, 24), date(2024, 6, 1), "HR_ADMIN", Decimal("1800000.00")),
    ("EMP-0005", "Divya", "Krishnan", "HR Executive", "Human Resources", "EMP-0004", "Female", date(1993, 7, 14), date(2024, 8, 10), "HR_EXECUTIVE", Decimal("720000.00")),
    ("EMP-0006", "Suresh", "Menon", "Operations Manager", "Operations", "EMP-0001", "Male", date(1984, 1, 30), date(2024, 6, 15), "DEPARTMENT_MANAGER", Decimal("2200000.00")),
    ("EMP-0007", "Karthik", "Raman", "Medical Coding Manager", "Medical Coding", "EMP-0006", "Male", date(1987, 9, 8), date(2024, 7, 1), "DEPARTMENT_MANAGER", Decimal("1500000.00")),
    ("EMP-0008", "Meera", "Iyer", "Inpatient Team Lead", "Medical Coding", "EMP-0007", "Female", date(1990, 3, 18), date(2024, 9, 1), "REPORTING_MANAGER", Decimal("960000.00")),
    ("EMP-0009", "Vikram", "Rao", "Outpatient Team Lead", "Medical Coding", "EMP-0007", "Male", date(1989, 12, 2), date(2024, 9, 1), "REPORTING_MANAGER", Decimal("960000.00")),
    ("EMP-0010", "Sanjay", "Kumar", "Senior Medical Coder", "Medical Coding", "EMP-0008", "Male", date(1992, 6, 11), date(2025, 1, 6), "EMPLOYEE", Decimal("660000.00")),
    ("EMP-0011", "Nisha", "Thomas", "Senior Medical Coder", "Medical Coding", "EMP-0009", "Female", date(1991, 10, 27), date(2025, 1, 15), "EMPLOYEE", Decimal("660000.00")),
    ("EMP-0012", "Ajay", "Kumar", "Medical Coder", "Medical Coding", "EMP-0008", "Male", date(1995, 5, 9), date(2025, 3, 3), "EMPLOYEE", Decimal("480000.00")),
    ("EMP-0013", "Lakshmi", "Devi", "Medical Coder", "Medical Coding", "EMP-0008", "Female", date(1996, 8, 22), date(2025, 4, 1), "EMPLOYEE", Decimal("480000.00")),
    ("EMP-0014", "Naveen", "Raj", "Medical Coder", "Medical Coding", "EMP-0009", "Male", date(1994, 11, 16), date(2025, 5, 5), "EMPLOYEE", Decimal("480000.00")),
    ("EMP-0015", "Sneha", "Patel", "Medical Coder", "Medical Coding", "EMP-0009", "Female", date(1997, 1, 25), date(2025, 6, 2), "EMPLOYEE", Decimal("480000.00")),
    ("EMP-0016", "Deepak", "Verma", "QA Manager", "Quality Assurance", "EMP-0006", "Male", date(1988, 4, 4), date(2024, 10, 1), "DEPARTMENT_MANAGER", Decimal("1350000.00")),
    ("EMP-0017", "Pooja", "Reddy", "QA Analyst", "Quality Assurance", "EMP-0016", "Female", date(1995, 9, 13), date(2025, 7, 1), "EMPLOYEE", Decimal("540000.00")),
    ("EMP-0018", "Maria", "Joseph", "Training Lead", "Training", "EMP-0006", "Female", date(1989, 7, 29), date(2024, 11, 4), "DEPARTMENT_MANAGER", Decimal("1080000.00")),
    ("EMP-0019", "Hari", "Prasad", "IT Support Engineer", "IT", "EMP-0002", "Male", date(1994, 3, 21), date(2025, 2, 10), "EMPLOYEE", Decimal("540000.00")),
]

DEPARTMENTS = [
    ("Management", "DEP_MGT"),
    ("IT", "DEP_IT"),
    ("Finance", "DEP_FIN"),
    ("Human Resources", "DEP_HR"),
    ("Operations", "DEP_OPS"),
    ("Medical Coding", "DEP_MCOD"),
    ("Quality Assurance", "DEP_QA"),
    ("Training", "DEP_TRN"),
]

DESIGNATIONS = [
    ("CEO", "DES_CEO", "Executive", "Management"),
    ("CTO", "DES_CTO", "Executive", "IT"),
    ("CFO", "DES_CFO", "Executive", "Finance"),
    ("HR Manager", "DES_HRM", "M2", "Human Resources"),
    ("HR Executive", "DES_HRE", "L2", "Human Resources"),
    ("Operations Manager", "DES_OPM", "M2", "Operations"),
    ("Medical Coding Manager", "DES_MCM", "M2", "Medical Coding"),
    ("Inpatient Team Lead", "DES_ITL", "M1", "Medical Coding"),
    ("Outpatient Team Lead", "DES_OTL", "M1", "Medical Coding"),
    ("Senior Medical Coder", "DES_SMC", "L3", "Medical Coding"),
    ("Medical Coder", "DES_MCD", "L2", "Medical Coding"),
    ("QA Manager", "DES_QAM", "M2", "Quality Assurance"),
    ("QA Analyst", "DES_QAA", "L2", "Quality Assurance"),
    ("Training Lead", "DES_TRL", "M1", "Training"),
    ("IT Support Engineer", "DES_ITS", "L2", "IT"),
]


def _generate_medaxis_logo_bytes() -> bytes:
    """Create a crisp 256x256 MedAxis PNG logo (passes >=200x200 validator)."""
    img = Image.new("RGBA", (256, 256), (18, 45, 66, 255))
    draw = ImageDraw.Draw(img)
    # Teal rounded inner emblem
    draw.rounded_rectangle([24, 24, 232, 232], radius=36, outline=(61, 210, 204, 255), width=8)
    # Medical cross accent top-right
    draw.rectangle([170, 48, 198, 108], fill=(61, 210, 204, 255))
    draw.rectangle([154, 64, 214, 92], fill=(61, 210, 204, 255))
    # Monogram text
    try:
        font = ImageFont.truetype("arial.ttf", 76)
        sub_font = ImageFont.truetype("arial.ttf", 22)
    except Exception:
        font = ImageFont.load_default()
        sub_font = ImageFont.load_default()
    draw.text((48, 92), "MA", fill=(255, 255, 255, 255), font=font)
    draw.text((48, 184), "MedAxis", fill=(61, 210, 204, 255), font=sub_font)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _generate_sample_pdf_bytes(title: str, subtitle: str, lines: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(54, 780, "MedAxis Healthcare Solutions Pvt. Ltd.")
    c.setFont("Helvetica", 10)
    c.drawString(54, 762, "Tidel Park, Taramani, Chennai, Tamil Nadu - 600113, India")
    c.line(54, 750, 540, 750)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(54, 720, title)
    c.setFont("Helvetica-Oblique", 10)
    c.drawString(54, 702, subtitle)
    y = 670
    c.setFont("Helvetica", 10)
    for line in lines:
        c.drawString(54, y, line)
        y -= 18
    c.save()
    return buf.getvalue()


class Command(BaseCommand):
    help = "Idempotently seed persistent MedAxis Healthcare Solutions Pvt. Ltd. demo data in its isolated tenant."

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            default=os.environ.get("MEDAXIS_DEMO_PASSWORD", ""),
            help="Optional local dev password to activate demo user logins (or set MEDAXIS_DEMO_PASSWORD env var).",
        )

    def handle(self, *args, **options):
        dev_password = (options.get("password") or "").strip()
        stats = {"created": 0, "existing": 0}

        def track(created: bool):
            stats["created" if created else "existing"] += 1

        seed_rbac_defaults()
        sa_user = User.objects.filter(is_super_admin=True).first()
        enterprise_plan = SubscriptionPlan.objects.filter(plan_code="ENTERPRISE", is_active=True).first()
        if not enterprise_plan:
            enterprise_plan, created = SubscriptionPlan.objects.get_or_create(
                plan_code="ENTERPRISE",
                defaults={
                    "plan_name": "R2S Enterprise",
                    "monthly_price_per_employee": Decimal("150.00"),
                    "annual_price_per_employee": Decimal("120.00"),
                    "minimum_employee_count": 10,
                    "maximum_employee_count": 10000,
                    "trial_days": 14,
                    "enabled_modules": [
                        "CORE_HR", "ATTENDANCE", "LEAVE", "PAYROLL", "DOCUMENTS",
                        "RECRUITMENT", "PERFORMANCE", "EXPENSES", "REPORTS",
                        "ASSETS", "OFFBOARDING", "LEARNING",
                    ],
                },
            )
            track(created)

        tenant = Tenant.objects.filter(company_name=MEDAXIS_COMPANY_NAME).first()
        if not tenant:
            reg = TenantRegistrationService.register_customer(
                company_data={
                    "company_name": MEDAXIS_COMPANY_NAME,
                    "legal_company_name": "MedAxis Healthcare Solutions Private Limited",
                    "company_email": MEDAXIS_COMPANY_EMAIL,
                    "company_phone": "+91 44 4200 8800",
                    "registered_address": "Module 402, 4th Floor, Tidel Park, Taramani",
                    "city": "Chennai",
                    "state": "Tamil Nadu",
                    "country": "India",
                    "pincode": "600113",
                    "timezone": "Asia/Kolkata",
                    "currency": "INR",
                    "date_format": "DD/MM/YYYY",
                    "financial_year_start": 4,
                },
                admin_data={
                    "first_name": "Arjun",
                    "last_name": "Mehta",
                    "email": f"arjun.mehta@{MEDAXIS_EMAIL_DOMAIN}",
                    "phone": "+91 98400 00001",
                    **({"password": dev_password} if dev_password else {}),
                },
                plan_id=enterprise_plan.id,
                billing_cycle=Subscription.BillingCycle.ANNUAL,
                employee_limit=250,
                activate_immediately=True,
                performed_by=sa_user,
            )
            tenant = reg["tenant"]
            track(True)
        else:
            track(False)

        if not tenant.company_logo:
            logo_bytes = _generate_medaxis_logo_bytes()
            tenant.company_logo.save("medaxis_logo.png", ContentFile(logo_bytes), save=True)

        # Ensure Active Enterprise Subscription
        sub = Subscription.objects.filter(tenant=tenant).order_by("-created_at").first()
        if sub and sub.subscription_plan_id != enterprise_plan.id:
            sub.subscription_plan = enterprise_plan
            sub.subscription_status = Subscription.Status.ACTIVE
            sub.save(update_fields=["subscription_plan", "subscription_status", "updated_at"])

        with tenant_context(tenant.id):
            # Branch
            branch_chn = Branch.objects.filter(tenant=tenant, is_head_office=True).first()
            if branch_chn:
                if branch_chn.name != "Chennai Delivery Centre":
                    branch_chn.name = "Chennai Delivery Centre"
                    branch_chn.city = "Chennai"
                    branch_chn.state = "Tamil Nadu"
                    branch_chn.save(update_fields=["name", "city", "state", "updated_at"])
                track(False)
            else:
                branch_chn = Branch.objects.create(
                    tenant=tenant,
                    name="Chennai Delivery Centre",
                    code="HQ-01",
                    address="Tidel Park, Taramani",
                    city="Chennai",
                    state="Tamil Nadu",
                    country="India",
                    is_head_office=True,
                    is_active=True,
                )
                track(True)

            # Departments
            dept_map = {}
            for d_name, d_code in DEPARTMENTS:
                d_obj = Department.objects.filter(tenant=tenant, name=d_name).first()
                if d_obj:
                    track(False)
                else:
                    d_obj = Department.objects.create(tenant=tenant, name=d_name, code=d_code, is_active=True)
                    track(True)
                dept_map[d_name] = d_obj

            # Designations
            desig_map = {}
            for title, code, level, d_name in DESIGNATIONS:
                des = Designation.objects.filter(tenant=tenant, title=title).first()
                if des:
                    track(False)
                else:
                    des = Designation.objects.create(
                        tenant=tenant,
                        title=title,
                        code=code,
                        level=level,
                        department=dept_map[d_name],
                        is_active=True,
                    )
                    track(True)
                desig_map[title] = des

            # Initial 19 Employees
            emp_map = {}
            role_cache = {r.code: r for r in Role.objects.filter(tenant=None)}
            for idx, (code, fn, ln, des_title, dept_name, mgr_code, gender, dob, doj, role_code, ctc) in enumerate(INITIAL_EMPLOYEES, start=1):
                email = f"{fn.lower()}.{ln.lower()}@{MEDAXIS_EMAIL_DOMAIN}"
                phone = f"+91 98400 {idx:05d}"
                emp = Employee.objects.filter(tenant=tenant, employee_code=code).first()
                if emp:
                    track(False)
                else:
                    emp = Employee.objects.create(
                        tenant=tenant,
                        employee_code=code,
                        first_name=fn,
                        last_name=ln,
                        email=email,
                        personal_email=f"{fn.lower()}.{ln.lower()}.personal@example.in",
                        phone=phone,
                        date_of_birth=dob,
                        gender=gender,
                        marital_status="Married" if idx <= 9 else "Single",
                        branch=branch_chn,
                        department=dept_map[dept_name],
                        designation=desig_map[des_title],
                        employment_type=Employee.EmploymentType.FULL_TIME,
                        biometric_enabled=False,
                        employment_status=Employee.EmploymentStatus.ACTIVE,
                        date_of_joining=doj,
                        confirmation_date=doj + timedelta(days=180),
                        current_address=f"{10 + idx}, Velachery Main Road, Chennai",
                        city="Chennai",
                        state="Tamil Nadu",
                        pincode="600042",
                        emergency_contact_name=f"{ln} Family",
                        emergency_contact_phone=f"+91 98401 {idx:05d}",
                        emergency_contact_relation="Spouse" if idx <= 9 else "Parent",
                        pan_number=f"MEDAX{idx:04d}K",
                        bank_name="HDFC Bank",
                        bank_account_number=f"5010008800{idx:04d}",
                        ifsc_code="HDFC0000412",
                    )
                    track(True)
                emp_map[code] = emp

            # Wire exact reporting hierarchy & department heads
            for code, _fn, _ln, _des, _dept, mgr_code, *_rest in INITIAL_EMPLOYEES:
                emp = emp_map[code]
                target_mgr = emp_map.get(mgr_code) if mgr_code else None
                if emp.reporting_manager_id != (target_mgr.id if target_mgr else None):
                    emp.reporting_manager = target_mgr
                    emp.save(update_fields=["reporting_manager", "updated_at"])

            dept_heads = {
                "Management": "EMP-0001",
                "IT": "EMP-0002",
                "Finance": "EMP-0003",
                "Human Resources": "EMP-0004",
                "Operations": "EMP-0006",
                "Medical Coding": "EMP-0007",
                "Quality Assurance": "EMP-0016",
                "Training": "EMP-0018",
            }
            for d_name, head_code in dept_heads.items():
                d_obj = dept_map[d_name]
                h_emp = emp_map[head_code]
                if d_obj.head_of_department_id != h_emp.id:
                    d_obj.head_of_department = h_emp
                    d_obj.save(update_fields=["head_of_department", "updated_at"])

            # User accounts & RBAC role mappings
            for code, _fn, _ln, _des, _dept, _mgr, _g, _dob, _doj, role_code, _ctc in INITIAL_EMPLOYEES:
                emp = emp_map[code]
                user = emp.user or User.objects.filter(email__iexact=emp.email).first()
                if not user:
                    user = User.objects.create_user(
                        email=emp.email,
                        password=dev_password if dev_password else None,
                        first_name=emp.first_name,
                        last_name=emp.last_name,
                        phone=emp.phone,
                        is_super_admin=False,
                        is_active=True,
                        email_verified=bool(dev_password),
                        status=User.Status.ACTIVE if dev_password else User.Status.PENDING,
                    )
                    track(True)
                else:
                    if dev_password:
                        user.set_password(dev_password)
                        user.status = User.Status.ACTIVE
                        user.is_active = True
                        user.email_verified = True
                        user.save(update_fields=["password", "status", "is_active", "email_verified", "updated_at"])
                    track(False)

                if emp.user_id != user.id:
                    emp.user = user
                    emp.save(update_fields=["user", "updated_at"])

                TenantMembership.objects.get_or_create(
                    user=user, tenant=tenant, defaults={"is_default": True, "is_active": True}
                )
                role_obj = role_cache.get(role_code)
                if role_obj:
                    UserRole.objects.get_or_create(tenant=tenant, user=user, role=role_obj)
                if code == "EMP-0003" and "DEPARTMENT_MANAGER" in role_cache:
                    UserRole.objects.get_or_create(tenant=tenant, user=user, role=role_cache["DEPARTMENT_MANAGER"])

                if not dev_password and user.status == User.Status.PENDING:
                    if not AccountToken.objects.filter(user=user, token_type=AccountToken.TokenType.ACTIVATION, used_at__isnull=True).exists():
                        AccountToken.objects.create(
                            user=user,
                            token_type=AccountToken.TokenType.ACTIVATION,
                            expires_at=timezone.now() + timedelta(days=7),
                        )

            # Shifts & Holidays
            shift_gen, c = Shift.objects.get_or_create(
                tenant=tenant,
                code="SH-GEN",
                defaults={
                    "name": "General Shift (09:00 - 18:00)",
                    "start_time": dt_time(9, 0),
                    "end_time": dt_time(18, 0),
                    "grace_minutes": 15,
                    "weekly_off_days": ["Saturday", "Sunday"],
                    "is_default": True,
                },
            )
            track(c)
            shift_us, c = Shift.objects.get_or_create(
                tenant=tenant,
                code="SH-RCM-EVE",
                defaults={
                    "name": "US RCM Coding Shift (14:00 - 23:00)",
                    "start_time": dt_time(14, 0),
                    "end_time": dt_time(23, 0),
                    "grace_minutes": 15,
                    "weekly_off_days": ["Saturday", "Sunday"],
                    "is_default": False,
                },
            )
            track(c)

            for code, emp in emp_map.items():
                assigned_shift = shift_us if code in ("EMP-0014", "EMP-0015") else shift_gen
                _, c = EmployeeShiftAssignment.objects.get_or_create(
                    tenant=tenant,
                    employee=emp,
                    shift=assigned_shift,
                    is_active=True,
                    defaults={"effective_from": date(2025, 1, 1)},
                )
                track(c)

            holidays = [
                ("Republic Day", date(2026, 1, 26), Holiday.HolidayType.NATIONAL),
                ("Tamil New Year", date(2026, 4, 14), Holiday.HolidayType.REGIONAL),
                ("Independence Day", date(2026, 8, 15), Holiday.HolidayType.NATIONAL),
                ("Gandhi Jayanti", date(2026, 10, 2), Holiday.HolidayType.NATIONAL),
                ("Diwali", date(2026, 11, 8), Holiday.HolidayType.COMPANY),
            ]
            for h_name, h_date, h_type in holidays:
                _, c = Holiday.objects.get_or_create(
                    tenant=tenant,
                    date=h_date,
                    name=h_name,
                    defaults={"holiday_type": h_type, "branch": branch_chn},
                )
                track(c)

            # Recent Attendance history (past 10 weekdays before today, plus earlier today logs for others so Ajay can demo live punch/regularization or review!)
            today = timezone.localdate()
            past_workdays = []
            cursor = today - timedelta(days=1)
            while len(past_workdays) < 8:
                if cursor.weekday() < 5:
                    past_workdays.append(cursor)
                cursor -= timedelta(days=1)

            for emp_code, emp in emp_map.items():
                for idx_d, d_val in enumerate(past_workdays):
                    is_ajay_late = (emp_code == "EMP-0012" and idx_d == 2)
                    in_t = dt_time(9, 28) if is_ajay_late else dt_time(9, 0)
                    out_t = dt_time(18, 15) if is_ajay_late else dt_time(18, 5)
                    _, c = AttendanceLog.objects.get_or_create(
                        tenant=tenant,
                        employee=emp,
                        attendance_date=d_val,
                        defaults={
                            "shift": shift_gen,
                            "check_in": timezone.make_aware(datetime.combine(d_val, in_t)),
                            "check_out": timezone.make_aware(datetime.combine(d_val, out_t)),
                            "work_hours": Decimal("8.78") if is_ajay_late else Decimal("9.08"),
                            "is_late": is_ajay_late,
                            "late_minutes": 13 if is_ajay_late else 0,
                            "source": AttendanceLog.Source.WEB,
                            "status": AttendanceLog.Status.LATE if is_ajay_late else AttendanceLog.Status.PRESENT,
                        },
                    )
                    track(c)
                # Seed today's check-in for most employees (leave Ajay EMP-0012 ready to punch/show live in ESS or pre-checked-in cleanly)
                if emp_code != "EMP-0012" and today.weekday() < 5:
                    _, c = AttendanceLog.objects.get_or_create(
                        tenant=tenant,
                        employee=emp,
                        attendance_date=today,
                        defaults={
                            "shift": shift_gen,
                            "check_in": timezone.make_aware(datetime.combine(today, dt_time(9, 2))),
                            "work_hours": Decimal("0.00"),
                            "source": AttendanceLog.Source.WEB,
                            "status": AttendanceLog.Status.PRESENT,
                        },
                    )
                    track(c)

            # Leave Types & Balances
            cl, c = LeaveType.objects.get_or_create(tenant=tenant, code="CL", defaults={"name": "Casual Leave", "annual_quota": Decimal("12.00")})
            track(c)
            sl, c = LeaveType.objects.get_or_create(tenant=tenant, code="SL", defaults={"name": "Sick Leave", "annual_quota": Decimal("10.00")})
            track(c)
            el, c = LeaveType.objects.get_or_create(tenant=tenant, code="EL", defaults={"name": "Earned Leave", "annual_quota": Decimal("15.00")})
            track(c)
            for emp in emp_map.values():
                for lt in (cl, sl, el):
                    bal = LeaveService.get_or_create_balance(tenant, emp, lt, today.year)
                    if bal.allocated != lt.annual_quota:
                        bal.allocated = lt.annual_quota
                        bal.save(update_fields=["allocated", "updated_at"])

            # Payroll Statutory Config, Role Salary Bands, Employee Compensations & Prior-Month Finalized Payslips
            PayrollService.seed_indian_statutory_defaults(tenant)
            RoleCompensationTemplate.objects.get_or_create(
                tenant=tenant,
                designation=desig_map["Medical Coder"],
                defaults={
                    "ctc_annual": Decimal("480000.00"),
                    "basic_monthly": Decimal("20000.00"),
                    "hra_monthly": Decimal("8000.00"),
                    "conveyance_monthly": Decimal("1600.00"),
                    "special_allowance_monthly": Decimal("10400.00"),
                    "work_state": "Tamil Nadu",
                    "tax_regime": "New",
                },
            )
            RoleCompensationTemplate.objects.get_or_create(
                tenant=tenant,
                designation=desig_map["QA Analyst"],
                defaults={
                    "ctc_annual": Decimal("540000.00"),
                    "basic_monthly": Decimal("22500.00"),
                    "hra_monthly": Decimal("9000.00"),
                    "conveyance_monthly": Decimal("1600.00"),
                    "special_allowance_monthly": Decimal("11900.00"),
                    "work_state": "Tamil Nadu",
                    "tax_regime": "New",
                },
            )

            for code, _fn, _ln, _des, _dept, _mgr, _g, _dob, doj, _rc, ctc_val in INITIAL_EMPLOYEES:
                emp = emp_map[code]
                if not EmployeeCompensation.objects.filter(tenant=tenant, employee=emp, is_active=True).exists():
                    monthly_gross = (ctc_val / Decimal("12")).quantize(Decimal("0.01"))
                    basic = (monthly_gross * Decimal("0.50")).quantize(Decimal("0.01"))
                    hra = (monthly_gross * Decimal("0.20")).quantize(Decimal("0.01"))
                    spec = monthly_gross - basic - hra
                    EmployeeCompensation.objects.create(
                        tenant=tenant,
                        employee=emp,
                        ctc_annual=ctc_val,
                        basic_monthly=basic,
                        hra_monthly=hra,
                        special_allowance_monthly=spec,
                        effective_from=doj,
                        work_state="Tamil Nadu",
                        tax_regime="New",
                        pf_applicable=True,
                        esi_applicable=monthly_gross <= Decimal("21000.00"),
                        pt_applicable=True,
                        lwf_applicable=True,
                        is_active=True,
                    )
                    track(True)
                TaxDeclaration.objects.get_or_create(
                    tenant=tenant,
                    employee=emp,
                    financial_year="2026-2027",
                    defaults={"tax_regime": "New", "section_80c": Decimal("150000.00")},
                )

            # Finalized prior-month PayrollRun + Published Payslips (so My Payslips & Payroll Analytics show real INR data)
            prev_month_anchor = today.replace(day=1) - timedelta(days=1)
            pm, py = prev_month_anchor.month, prev_month_anchor.year
            existing_run = PayrollRun.objects.filter(tenant=tenant, month=pm, year=py).first()
            if not existing_run:
                hr_mgr = emp_map["EMP-0004"].user
                run = PayrollService.process_payroll(tenant=tenant, month=pm, year=py, performed_by=hr_mgr)
                PayrollService.approve_payroll(tenant=tenant, run=run, approver=hr_mgr)
                track(True)
            else:
                if not existing_run.payslips.filter(is_published=True).exists():
                    existing_run.payslips.update(is_published=True)
                track(False)

            # ESS Documents, Letters, Expense Claim for Ajay Kumar (EMP-0012)
            ajay = emp_map["EMP-0012"]
            ajay_docs = [
                ("MedAxis Appointment Letter", EmployeeDocument.Category.OFFER_LETTER, "medaxis_appointment_EMP0012.pdf", ["Issued to: Ajay Kumar (EMP-0012)", "Designation: Medical Coder", "Date of Joining: 2025-03-03", "Location: Chennai Delivery Centre"]),
                ("AAPC Certified Professional Coder (CPC)", EmployeeDocument.Category.EDUCATION, "ajay_cpc_certificate.pdf", ["Credential: AAPC CPC Certification", "Holder: Ajay Kumar (EMP-0012)", "Status: Verified by MedAxis HR"]),
                ("PAN Identity Verification", EmployeeDocument.Category.IDENTITY, "ajay_pan_verified.pdf", ["Document: PAN Card Verification", "Holder: Ajay Kumar (EMP-0012)", "Verified By: Ananya Sharma (HR Manager)"]),
            ]
            for d_title, d_cat, d_fname, d_lines in ajay_docs:
                if not EmployeeDocument.objects.filter(tenant=tenant, employee=ajay, title=d_title).exists():
                    pdf_bytes = _generate_sample_pdf_bytes(d_title, "MedAxis Verified Employee Record", d_lines)
                    doc = EmployeeDocument(
                        tenant=tenant,
                        employee=ajay,
                        title=d_title,
                        category=d_cat,
                        file_name=d_fname,
                        file_size=len(pdf_bytes),
                        is_verified=True,
                        uploaded_by=emp_map["EMP-0004"].user,
                        verified_by=emp_map["EMP-0004"].user,
                    )
                    doc.file.save(d_fname, ContentFile(pdf_bytes), save=True)
                    track(True)

            if not HRLetterRequest.objects.filter(tenant=tenant, employee=ajay, request_number="LTR-MED-0001").exists():
                HRLetterRequest.objects.create(
                    tenant=tenant,
                    request_number="LTR-MED-0001",
                    employee=ajay,
                    letter_type="Bonafide",
                    addressed_to="State Bank of India, Velachery Branch",
                    purpose="Employee housing lease verification",
                    status="Issued",
                    reviewed_by=emp_map["EMP-0004"].user,
                    issued_date=today - timedelta(days=10),
                    letter_content=(
                        f"{MEDAXIS_COMPANY_NAME}\n"
                        "Tidel Park, Taramani, Chennai, Tamil Nadu\n\n"
                        "State Bank of India, Velachery Branch,\n\n"
                        "Subject: Bonafide Certificate\n\n"
                        "This is to certify that Ajay Kumar (EMP-0012) is employed with "
                        f"{MEDAXIS_COMPANY_NAME} as Medical Coder in the Medical Coding department "
                        "since 2025-03-03 (Employment Status: Active).\n\n"
                        "This letter is issued upon the employee's request for housing lease verification.\n\n"
                        f"For {MEDAXIS_COMPANY_NAME},\n"
                        "Authorized Signatory (HR Department)"
                    ),
                )
                track(True)

            if not ExpenseClaim.objects.filter(tenant=tenant, employee=ajay, title="AAPC Coding Reference Manual & Broadband").exists():
                ExpenseClaim.objects.create(
                    tenant=tenant,
                    employee=ajay,
                    title="AAPC Coding Reference Manual & Broadband",
                    category=ExpenseClaim.Category.INTERNET,
                    expense_date=today - timedelta(days=6),
                    amount=Decimal("2400.00"),
                    status=ExpenseClaim.Status.APPROVED,
                    reviewed_by=emp_map["EMP-0003"].user,
                )
                track(True)

            # Performance & Training (Coding Accuracy, Productivity & QA Audits)
            cyc, c = AppraisalCycle.objects.get_or_create(
                tenant=tenant,
                name="FY 2026-27 MedAxis Quality & Productivity Cycle",
                defaults={"financial_year": "2026-2027", "start_date": date(2026, 4, 1), "end_date": date(2027, 3, 31)},
            )
            track(c)
            goal_specs = [
                (ajay, "Maintain >= 98.5% ICD-10-CM Coding Accuracy", Decimal("40.00"), 80),
                (ajay, "Complete 130+ Outpatient & Inpatient Charts Weekly", Decimal("35.00"), 70),
                (emp_map["EMP-0017"], "Zero Missed QA Audit Escalations on US RCM Charts", Decimal("50.00"), 90),
            ]
            for g_emp, g_title, g_wt, g_pct in goal_specs:
                _, c = EmployeeGoal.objects.get_or_create(
                    tenant=tenant,
                    cycle=cyc,
                    employee=g_emp,
                    title=g_title,
                    defaults={"weightage": g_wt, "progress_percent": g_pct, "status": EmployeeGoal.Status.IN_PROGRESS},
                )
                track(c)

            PerformanceReview.objects.get_or_create(
                tenant=tenant, cycle=cyc, employee=emp_map["EMP-0017"],
                defaults={
                    "reviewer": emp_map["EMP-0016"].user,
                    "self_rating": Decimal("4.4"),
                    "manager_rating": Decimal("4.6"),
                    "self_comments": "Audited 1,400 coding charts with 99.1% QA precision.",
                    "manager_comments": "Exceeds QA quality benchmark.",
                    "status": PerformanceReview.Status.COMPLETED,
                },
            )
            PerformanceReview.objects.get_or_create(
                tenant=tenant, cycle=cyc, employee=ajay,
                defaults={"status": PerformanceReview.Status.SELF_REVIEW},
            )

            courses = [
                ("MED-HIPAA-01", "HIPAA Privacy & US Healthcare Compliance", "Compliance", Decimal("4.0"), True, "HIPAA Certified"),
                ("MED-ICD10-02", "ICD-10-CM & CPT Coding Refresher", "Domain", Decimal("8.0"), True, "RCM Coder Badge"),
                ("MED-QA-03", "Medical Coding QA Chart Audit Standards", "Technical", Decimal("6.0"), False, "QA Auditor Cert"),
            ]
            course_map = {}
            for c_code, c_title, c_cat, c_hrs, c_mand, c_cert in courses:
                co, c = TrainingCourse.objects.get_or_create(
                    tenant=tenant,
                    code=c_code,
                    defaults={
                        "title": c_title, "category": c_cat, "duration_hours": c_hrs,
                        "is_mandatory": c_mand, "certification_name": c_cert, "instructor": "Maria Joseph",
                    },
                )
                track(c)
                course_map[c_code] = co

            EmployeeTraining.objects.get_or_create(
                tenant=tenant, course=course_map["MED-HIPAA-01"], employee=ajay,
                defaults={"status": "Completed", "progress_percent": 100, "completed_at": today - timedelta(days=15), "certificate_number": "MED-HIPAA-2026-012"},
            )
            EmployeeTraining.objects.get_or_create(
                tenant=tenant, course=course_map["MED-ICD10-02"], employee=ajay,
                defaults={"status": "In Progress", "progress_percent": 60},
            )

            # Announcements, Policies, Assets & Approval Workflow
            Announcement.objects.get_or_create(
                tenant=tenant,
                title="Chennai US Healthcare Delivery Centre Launch",
                defaults={
                    "content": "Welcome to MedAxis Chennai! Please review the General Shift (09:00-18:00) and HIPAA Compliance guidelines in HR Policies.",
                    "priority": Announcement.Priority.IMPORTANT,
                    "published_by": emp_map["EMP-0001"].user,
                },
            )
            CompanyPolicy.objects.get_or_create(
                tenant=tenant,
                code="POL-HIPAA-01",
                defaults={
                    "title": "MedAxis HIPAA & Patient Data Privacy Policy",
                    "version": "1.0",
                    "category": "Compliance",
                    "content": "Strict prohibition of unauthorized PHI downloads or external sharing across all US RCM coding workstations.",
                },
            )
            Asset.objects.get_or_create(
                tenant=tenant,
                asset_tag="MED-WS-012",
                defaults={
                    "name": "Dual-Monitor Coding Workstation",
                    "category": Asset.Category.LAPTOP,
                    "make": "Dell",
                    "model_name": "Latitude 5440",
                    "serial_number": "MED-DL-5440-012",
                    "assigned_to": ajay,
                    "assigned_date": ajay.date_of_joining,
                    "status": Asset.Status.ASSIGNED,
                },
            )
            wf, wf_c = Workflow.objects.get_or_create(
                tenant=tenant,
                name="Standard Leave & Expense Approval",
                module="Leave",
                defaults={"min_amount": Decimal("0.00"), "is_active": True},
            )
            if wf_c:
                WorkflowStep.objects.create(tenant=tenant, workflow=wf, step_order=1, approver_role_code="REPORTING_MANAGER", approver_label="Team Lead / Reporting Manager")
                WorkflowStep.objects.create(tenant=tenant, workflow=wf, step_order=2, approver_role_code="HR_ADMIN", approver_label="HR Manager")

            # Recruitment Job Openings & 4 Named Demo Candidates
            job_mc = JobPosting.objects.filter(tenant=tenant, title="Medical Coder").first()
            if not job_mc:
                job_mc = JobPosting.objects.create(
                    tenant=tenant,
                    title="Medical Coder",
                    code="JO_10001",
                    department=dept_map["Medical Coding"],
                    designation=desig_map["Medical Coder"],
                    employment_type="Full-Time",
                    openings_count=5,
                    location="Chennai, Tamil Nadu",
                    description="US Healthcare RCM Medical Coding (ICD-10-CM, CPT, HCPCS). 1-3 years experience; AAPC CPC preferred.",
                    posted_by=emp_map["EMP-0004"].user,
                )
                track(True)

            job_qa = JobPosting.objects.filter(tenant=tenant, title="QA Analyst").first()
            if not job_qa:
                job_qa = JobPosting.objects.create(
                    tenant=tenant,
                    title="QA Analyst",
                    code="JO_10002",
                    department=dept_map["Quality Assurance"],
                    designation=desig_map["QA Analyst"],
                    employment_type="Full-Time",
                    openings_count=2,
                    location="Chennai, Tamil Nadu",
                    description="Audit inpatient & outpatient medical coding charts and maintain >=98% client quality compliance.",
                    posted_by=emp_map["EMP-0004"].user,
                )
                track(True)

            # Candidate 1: Rohan S (Medical Coder - Offer Accepted, joins live as EMP-0020 in demo OR preserved if already joined)
            rohan_email = f"rohan.s@candidate.{MEDAXIS_EMAIL_DOMAIN}"
            cand_rohan = CandidateApplication.objects.filter(tenant=tenant, email=rohan_email).first()
            if not cand_rohan:
                cand_rohan = CandidateApplication.objects.create(
                    tenant=tenant,
                    job_posting=job_mc,
                    full_name="Rohan S",
                    email=rohan_email,
                    phone="+91 98409 10001",
                    gender="Male",
                    experience_years=Decimal("2.5"),
                    stage=CandidateApplication.Stage.OFFER_ACCEPTED,
                    interview_date=timezone.make_aware(datetime.combine(today - timedelta(days=5), dt_time(11, 0))),
                    interview_mode="Video",
                    interview_panel=f"{emp_map['EMP-0007'].full_name} (EMP-0007), {emp_map['EMP-0008'].full_name} (EMP-0008)",
                    interview_feedback="Strong ICD-10-CM & CPT coding accuracy (99%). Recommended for hire.",
                    rating=5,
                )
                CandidateStageHistory.objects.create(tenant=tenant, candidate=cand_rohan, from_stage="", to_stage="Applied", changed_at=timezone.now() - timedelta(days=9), notes="Application submitted")
                CandidateStageHistory.objects.create(tenant=tenant, candidate=cand_rohan, from_stage="Applied", to_stage="Screening", changed_at=timezone.now() - timedelta(days=7), changed_by=emp_map["EMP-0005"].user, notes="CPC certification verified")
                CandidateStageHistory.objects.create(tenant=tenant, candidate=cand_rohan, from_stage="Screening", to_stage="Interview", changed_at=timezone.now() - timedelta(days=5), changed_by=emp_map["EMP-0004"].user, notes="Technical coding panel interview completed")
                ofr_r = CandidateOffer.objects.create(
                    tenant=tenant,
                    candidate=cand_rohan,
                    offer_number="OFR_1001",
                    offered_designation=desig_map["Medical Coder"],
                    department=dept_map["Medical Coding"],
                    offered_role_title="Medical Coder",
                    work_location="Chennai, Tamil Nadu",
                    proposed_joining_date=today,
                    offer_valid_until=today + timedelta(days=10),
                    ctc_annual=Decimal("480000.00"),
                    basic_monthly=Decimal("20000.00"),
                    hra_monthly=Decimal("8000.00"),
                    conveyance_monthly=Decimal("1600.00"),
                    special_allowance_monthly=Decimal("10400.00"),
                    work_state="Tamil Nadu",
                    status=CandidateOffer.Status.ACCEPTED,
                    released_by=emp_map["EMP-0004"].user,
                    released_at=timezone.now() - timedelta(days=3),
                    responded_at=timezone.now() - timedelta(days=1),
                    accepted_signature_name="Rohan S",
                )
                CandidateStageHistory.objects.create(tenant=tenant, candidate=cand_rohan, from_stage="Interview", to_stage="Offered", changed_at=ofr_r.released_at, changed_by=emp_map["EMP-0004"].user, notes=f"Offer {ofr_r.offer_number} released")
                CandidateStageHistory.objects.create(tenant=tenant, candidate=cand_rohan, from_stage="Offered", to_stage="Offer Accepted", changed_at=ofr_r.responded_at, notes="Candidate accepted offer digitally")
                track(True)
            else:
                track(False)

            # Candidate 2: Aishwarya M (Medical Coder - Offer Issued, awaiting joining)
            aish_email = f"aishwarya.m@candidate.{MEDAXIS_EMAIL_DOMAIN}"
            if not CandidateApplication.objects.filter(tenant=tenant, email=aish_email).exists():
                cand_aish = CandidateApplication.objects.create(
                    tenant=tenant,
                    job_posting=job_mc,
                    full_name="Aishwarya M",
                    email=aish_email,
                    phone="+91 98409 10002",
                    gender="Female",
                    experience_years=Decimal("2.0"),
                    stage=CandidateApplication.Stage.OFFERED,
                    interview_date=timezone.make_aware(datetime.combine(today - timedelta(days=3), dt_time(15, 0))),
                    interview_mode="Video",
                    interview_panel=f"{emp_map['EMP-0009'].full_name} (EMP-0009)",
                    interview_feedback="Good outpatient CPT knowledge; offer issued.",
                    rating=4,
                )
                ofr_a = CandidateOffer.objects.create(
                    tenant=tenant,
                    candidate=cand_aish,
                    offer_number="OFR_1002",
                    offered_designation=desig_map["Medical Coder"],
                    department=dept_map["Medical Coding"],
                    offered_role_title="Medical Coder",
                    work_location="Chennai, Tamil Nadu",
                    proposed_joining_date=today + timedelta(days=14),
                    offer_valid_until=today + timedelta(days=7),
                    ctc_annual=Decimal("480000.00"),
                    basic_monthly=Decimal("20000.00"),
                    hra_monthly=Decimal("8000.00"),
                    conveyance_monthly=Decimal("1600.00"),
                    special_allowance_monthly=Decimal("10400.00"),
                    work_state="Tamil Nadu",
                    status=CandidateOffer.Status.RELEASED,
                    released_by=emp_map["EMP-0004"].user,
                    released_at=timezone.now() - timedelta(days=1),
                )
                CandidateStageHistory.objects.create(tenant=tenant, candidate=cand_aish, from_stage="", to_stage="Applied", changed_at=timezone.now() - timedelta(days=6), notes="Application submitted")
                CandidateStageHistory.objects.create(tenant=tenant, candidate=cand_aish, from_stage="Applied", to_stage="Interview", changed_at=timezone.now() - timedelta(days=3), changed_by=emp_map["EMP-0004"].user, notes="Outpatient interview completed")
                CandidateStageHistory.objects.create(tenant=tenant, candidate=cand_aish, from_stage="Interview", to_stage="Offered", changed_at=ofr_a.released_at, changed_by=emp_map["EMP-0004"].user, notes=f"Offer {ofr_a.offer_number} issued; awaiting candidate acceptance")
                track(True)

            # Candidate 3: David P (QA Analyst - Interview unsuccessful & Rejected)
            david_email = f"david.p@candidate.{MEDAXIS_EMAIL_DOMAIN}"
            if not CandidateApplication.objects.filter(tenant=tenant, email=david_email).exists():
                cand_david = CandidateApplication.objects.create(
                    tenant=tenant,
                    job_posting=job_qa,
                    full_name="David P",
                    email=david_email,
                    phone="+91 98409 10003",
                    gender="Male",
                    experience_years=Decimal("1.5"),
                    stage=CandidateApplication.Stage.REJECTED,
                    interview_date=timezone.make_aware(datetime.combine(today - timedelta(days=4), dt_time(14, 0))),
                    interview_mode="In-Person",
                    interview_panel=f"{emp_map['EMP-0016'].full_name} (EMP-0016)",
                    interview_feedback="Interview unsuccessful: insufficient ICD-10-PCS audit accuracy.",
                    rating=2,
                )
                CandidateStageHistory.objects.create(tenant=tenant, candidate=cand_david, from_stage="", to_stage="Applied", changed_at=timezone.now() - timedelta(days=8), notes="Application submitted")
                CandidateStageHistory.objects.create(tenant=tenant, candidate=cand_david, from_stage="Applied", to_stage="Interview", changed_at=timezone.now() - timedelta(days=4), changed_by=emp_map["EMP-0016"].user, notes="QA technical assessment")
                CandidateStageHistory.objects.create(tenant=tenant, candidate=cand_david, from_stage="Interview", to_stage="Rejected", changed_at=timezone.now() - timedelta(days=2), changed_by=emp_map["EMP-0016"].user, notes="Did not meet QA chart audit accuracy benchmark")
                track(True)

            # Candidate 4: Kavitha R (Medical Coder - Screening in progress)
            kavitha_email = f"kavitha.r@candidate.{MEDAXIS_EMAIL_DOMAIN}"
            if not CandidateApplication.objects.filter(tenant=tenant, email=kavitha_email).exists():
                cand_kav = CandidateApplication.objects.create(
                    tenant=tenant,
                    job_posting=job_mc,
                    full_name="Kavitha R",
                    email=kavitha_email,
                    phone="+91 98409 10004",
                    gender="Female",
                    experience_years=Decimal("1.8"),
                    stage=CandidateApplication.Stage.SCREENING,
                    notes="HR screening in progress; verifying CPC credential.",
                )
                CandidateStageHistory.objects.create(tenant=tenant, candidate=cand_kav, from_stage="", to_stage="Applied", changed_at=timezone.now() - timedelta(days=2), notes="Application submitted")
                CandidateStageHistory.objects.create(tenant=tenant, candidate=cand_kav, from_stage="Applied", to_stage="Screening", changed_at=timezone.now() - timedelta(days=1), changed_by=emp_map["EMP-0005"].user, notes="HR screening in progress")
                track(True)

        emp_total = Employee.unscoped_objects.filter(tenant=tenant).count()
        self.stdout.write(
            self.style.SUCCESS(
                f"MedAxis Demo Ready -> Tenant: {tenant.company_name} ({tenant.tenant_code}, id={tenant.id}) | "
                f"Employees: {emp_total} | Created: {stats['created']} | Preserved Existing: {stats['existing']}"
            )
        )
