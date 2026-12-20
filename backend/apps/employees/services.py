import csv
import io
from datetime import date, timedelta
from typing import Dict, List

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import AccountToken, TenantMembership, User
from apps.audit.services import AuditService
from apps.employees.models import (
    Department,
    Designation,
    Employee,
    EmployeeLifecycleEvent,
    EmployeeOnboardingTask,
)
from apps.notifications.services import NotificationService
from apps.permissions.models import Role, UserRole

DEFAULT_ONBOARDING_TASKS = [
    ("Submit Identity & Address Proofs", EmployeeOnboardingTask.Category.HR),
    ("Sign Offer Letter & NDA", EmployeeOnboardingTask.Category.HR),
    ("Provision Corporate Email & Laptop", EmployeeOnboardingTask.Category.IT),
    ("Submit PAN, UAN & Bank Details", EmployeeOnboardingTask.Category.COMPLIANCE),
    ("Issue Office Access Card", EmployeeOnboardingTask.Category.FACILITIES),
]


class EmployeeService:
    @staticmethod
    def ensure_capacity(tenant, additional_count: int = 1):
        active_statuses = [
            Employee.EmploymentStatus.ONBOARDING,
            Employee.EmploymentStatus.PROBATION,
            Employee.EmploymentStatus.ACTIVE,
            Employee.EmploymentStatus.NOTICE_PERIOD,
        ]
        current = Employee.objects.filter(tenant=tenant, employment_status__in=active_statuses).count()
        if current + additional_count > tenant.employee_limit:
            raise ValidationError(
                f"Employee limit ({tenant.employee_limit}) reached. Currently {current} active/onboarding employees."
            )

    @staticmethod
    @transaction.atomic
    def create_employee(*, tenant, validated_data: dict, performed_by=None, request=None) -> Employee:
        status_val = validated_data.get("employment_status", Employee.EmploymentStatus.ONBOARDING)
        if status_val not in (Employee.EmploymentStatus.DRAFT, Employee.EmploymentStatus.INACTIVE, Employee.EmploymentStatus.TERMINATED):
            EmployeeService.ensure_capacity(tenant, 1)

        emp = Employee.objects.create(tenant=tenant, **validated_data)

        if emp.employment_status == Employee.EmploymentStatus.ONBOARDING:
            due = timezone.now().date() + timedelta(days=7)
            for title, cat in DEFAULT_ONBOARDING_TASKS:
                EmployeeOnboardingTask.objects.create(
                    tenant=tenant,
                    employee=emp,
                    title=title,
                    category=cat,
                    due_date=due,
                )

        EmployeeLifecycleEvent.objects.create(
            tenant=tenant,
            employee=emp,
            event_type=EmployeeLifecycleEvent.EventType.HIRED,
            effective_date=emp.date_of_joining or timezone.now().date(),
            new_value=emp.employment_status,
            remarks="Employee profile created",
            recorded_by=performed_by,
        )

        AuditService.log(
            action="EMPLOYEE_CREATED",
            module="Employees",
            user=performed_by,
            tenant=tenant,
            request=request,
            record_reference=emp.employee_code,
            success=True,
            details={"employee_code": emp.employee_code, "status": emp.employment_status},
        )
        return emp

    @staticmethod
    @transaction.atomic
    def provision_ess_account(*, tenant, employee: Employee, password: str = "", performed_by=None, request=None):
        if employee.user_id:
            existing_user = employee.user
            if password and existing_user.status == User.Status.PENDING:
                existing_user.set_password(password)
                existing_user.status = User.Status.ACTIVE
                existing_user.email_verified = True
                existing_user.save(update_fields=["password", "status", "email_verified", "updated_at"])
            return existing_user

        email = employee.email.strip().lower()
        user = User.objects.filter(email__iexact=email).first()
        if not user:
            user = User.objects.create_user(
                email=email,
                password=password if password else None,
                first_name=employee.first_name,
                last_name=employee.last_name,
                phone=employee.phone,
                is_super_admin=False,
                is_active=True,
                email_verified=bool(password),
                status=User.Status.ACTIVE if password else User.Status.PENDING,
            )

        TenantMembership.objects.get_or_create(
            user=user,
            tenant=tenant,
            defaults={"is_default": True, "is_active": True},
        )
        emp_role = Role.objects.filter(tenant=None, code="EMPLOYEE").first()
        if emp_role:
            UserRole.objects.get_or_create(
                tenant=tenant,
                user=user,
                role=emp_role,
                defaults={"assigned_by": performed_by},
            )

        employee.user = user
        employee.save(update_fields=["user", "updated_at"])

        if user.status == User.Status.PENDING:
            token_obj = AccountToken.objects.create(
                user=user,
                token_type=AccountToken.TokenType.ACTIVATION,
                expires_at=timezone.now() + timedelta(hours=48),
            )
            NotificationService.send_account_activation(
                user=user,
                token=str(token_obj.token),
                company_name=tenant.company_name,
                tenant_id=tenant.id,
            )

        AuditService.log(
            action="ESS_ACCOUNT_PROVISIONED",
            module="Employees",
            user=performed_by,
            tenant=tenant,
            request=request,
            record_reference=employee.employee_code,
            success=True,
        )
        return user

    @staticmethod
    def sync_user_access_for_status(*, tenant, employee: Employee, performed_by=None, request=None):
        """Automatically suspend company portal access when an employee is Terminated or Inactive."""
        from apps.accounts.models import UserSession

        if not employee.user_id:
            return
        if employee.employment_status in (
            Employee.EmploymentStatus.TERMINATED,
            Employee.EmploymentStatus.INACTIVE,
        ):
            user = employee.user
            user.status = User.Status.SUSPENDED
            user.save(update_fields=["status", "updated_at"])
            TenantMembership.objects.filter(tenant=tenant, user=user).update(is_active=False)
            UserSession.objects.filter(tenant=tenant, user=user).update(is_revoked=True)
            AuditService.log(
                action="EMPLOYEE_ACCESS_REVOKED",
                module="Employees",
                user=performed_by,
                tenant=tenant,
                request=request,
                record_reference=employee.employee_code,
                success=True,
                details={"reason": f"Employment status changed to {employee.employment_status}"},
            )

    @staticmethod
    def build_org_chart(tenant) -> List[dict]:
        employees = list(
            Employee.objects.select_related("department", "designation")
            .filter(tenant=tenant)
            .exclude(employment_status__in=[Employee.EmploymentStatus.TERMINATED, Employee.EmploymentStatus.INACTIVE])
            .order_by("employee_code")
        )
        nodes: Dict[int, dict] = {}
        for emp in employees:
            nodes[emp.id] = {
                "id": emp.id,
                "employee_code": emp.employee_code,
                "full_name": emp.full_name,
                "department": emp.department.name if emp.department else None,
                "designation": emp.designation.title if emp.designation else None,
                "employment_status": emp.employment_status,
                "reporting_manager_id": emp.reporting_manager_id,
                "children": [],
            }

        roots = []
        for emp in employees:
            node = nodes[emp.id]
            mgr_id = emp.reporting_manager_id
            if mgr_id and mgr_id in nodes:
                nodes[mgr_id]["children"].append(node)
            else:
                roots.append(node)
        return roots

    @staticmethod
    @transaction.atomic
    def bulk_import_csv(*, tenant, csv_text: str, performed_by=None, request=None) -> dict:
        reader = csv.DictReader(io.StringIO(csv_text.lstrip("\ufeff").strip()))
        rows = list(reader)
        if not rows:
            raise ValidationError("CSV file is empty.")

        EmployeeService.ensure_capacity(tenant, len(rows))

        dept_map = {d.code.upper(): d for d in Department.objects.filter(tenant=tenant)}
        desig_map = {d.code.upper(): d for d in Designation.objects.filter(tenant=tenant)}

        created = 0
        errors = []
        for idx, row in enumerate(rows, start=2):
            code = (row.get("employee_code") or "").strip()
            first = (row.get("first_name") or "").strip()
            last = (row.get("last_name") or "").strip()
            email = (row.get("email") or "").strip().lower()
            if not code or not first or not last or not email:
                errors.append(f"Row {idx}: employee_code, first_name, last_name, email are required.")
                continue

            if Employee.objects.filter(tenant=tenant, employee_code=code).exists():
                errors.append(f"Row {idx}: employee_code '{code}' already exists.")
                continue

            dept = dept_map.get((row.get("department_code") or "").strip().upper())
            desig = desig_map.get((row.get("designation_code") or "").strip().upper())
            doj_raw = (row.get("date_of_joining") or "").strip()
            doj = date.fromisoformat(doj_raw) if doj_raw else None

            EmployeeService.create_employee(
                tenant=tenant,
                validated_data={
                    "employee_code": code,
                    "first_name": first,
                    "last_name": last,
                    "email": email,
                    "phone": (row.get("phone") or "").strip(),
                    "department": dept,
                    "designation": desig,
                    "employment_type": (row.get("employment_type") or Employee.EmploymentType.FULL_TIME).strip(),
                    "employment_status": (row.get("employment_status") or Employee.EmploymentStatus.ACTIVE).strip(),
                    "date_of_joining": doj,
                },
                performed_by=performed_by,
                request=request,
            )
            created += 1

        if errors:
            raise ValidationError({"row_errors": errors})

        return {"created": created}
