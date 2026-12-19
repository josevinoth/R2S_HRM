from typing import List
from django.db import transaction

from apps.permissions.models import Permission, Role, RolePermission, UserRole

GRANULAR_PERMISSIONS = [
    ("view_employee", "View Employee", "Employees", "View employee directory and profiles"),
    ("add_employee", "Add Employee", "Employees", "Create new employee records"),
    ("edit_employee", "Edit Employee", "Employees", "Update employee details and documents"),
    ("delete_employee", "Delete Employee", "Employees", "Delete or archive employee records"),
    ("view_payroll", "View Payroll", "Payroll", "View salary and payroll configuration"),
    ("process_payroll", "Process Payroll", "Payroll", "Run and process payroll"),
    ("approve_payroll", "Approve Payroll", "Payroll", "Approve payroll runs for disbursement"),
    ("view_attendance", "View Attendance", "Attendance", "View attendance logs"),
    ("manage_attendance", "Manage Attendance", "Attendance", "Create and update attendance records"),
    ("manage_leave", "Manage Leave", "Leave", "Configure and manage leave policies"),
    ("approve_leave", "Approve Leave", "Leave", "Approve or reject leave requests"),
    ("manage_recruitment", "Manage Recruitment", "Recruitment", "Manage job openings and candidates"),
    ("manage_performance", "Manage Performance", "Performance", "Manage appraisals and goals"),
    ("manage_company_settings", "Manage Company Settings", "Settings", "Update company profile and settings"),
    ("manage_users", "Manage Users", "Users", "Invite, manage, and assign roles to company users"),
]

SYSTEM_ROLES = {
    "COMPANY_ADMIN": {
        "name": "Company Admin",
        "description": "Full administrative access within the customer company",
        "permissions": [p[0] for p in GRANULAR_PERMISSIONS],
    },
    "HR_ADMIN": {
        "name": "HR Admin",
        "description": "Full HR operations and user management",
        "permissions": [
            "view_employee", "add_employee", "edit_employee", "delete_employee",
            "view_attendance", "manage_attendance", "manage_leave", "approve_leave",
            "manage_recruitment", "manage_performance", "manage_users",
        ],
    },
    "HR_EXECUTIVE": {
        "name": "HR Executive",
        "description": "Day-to-day HR operations",
        "permissions": [
            "view_employee", "add_employee", "edit_employee",
            "view_attendance", "manage_attendance", "manage_leave", "manage_recruitment",
        ],
    },
    "DEPARTMENT_MANAGER": {
        "name": "Department Manager",
        "description": "Manage department team attendance, leave, and performance",
        "permissions": ["view_employee", "view_attendance", "approve_leave", "manage_performance"],
    },
    "REPORTING_MANAGER": {
        "name": "Reporting Manager",
        "description": "Approve leave and view direct reports",
        "permissions": ["view_employee", "view_attendance", "approve_leave"],
    },
    "PAYROLL_ADMIN": {
        "name": "Payroll Admin",
        "description": "Manage and process payroll",
        "permissions": ["view_employee", "view_payroll", "process_payroll", "approve_payroll", "view_attendance"],
    },
    "FINANCE_USER": {
        "name": "Finance User",
        "description": "View and approve payroll disbursements",
        "permissions": ["view_payroll", "approve_payroll"],
    },
    "EMPLOYEE": {
        "name": "Employee",
        "description": "Standard employee self-service access",
        "permissions": ["view_attendance"],
    },
}


@transaction.atomic
def seed_rbac_defaults():
    """Idempotently seed all granular permissions and system role templates."""
    perm_map = {}
    for code, name, module, desc in GRANULAR_PERMISSIONS:
        perm, _ = Permission.objects.update_or_create(
            code=code,
            defaults={"name": name, "module": module, "description": desc},
        )
        perm_map[code] = perm

    for code, role_def in SYSTEM_ROLES.items():
        role, _ = Role.objects.update_or_create(
            tenant=None,
            code=code,
            defaults={
                "name": role_def["name"],
                "description": role_def["description"],
                "is_system_role": True,
                "is_active": True,
            },
        )
        desired_codes = set(role_def["permissions"])
        RolePermission.objects.filter(role=role).exclude(permission__code__in=desired_codes).delete()
        for pcode in desired_codes:
            RolePermission.objects.get_or_create(role=role, permission=perm_map[pcode])


def get_user_permissions(user, tenant) -> List[str]:
    if not user or not user.is_authenticated or not tenant:
        return []
    if user.is_super_admin:
        return []
    codes = (
        Permission.objects.filter(
            role_permissions__role__user_assignments__user=user,
            role_permissions__role__user_assignments__tenant=tenant,
            role_permissions__role__is_active=True,
        )
        .values_list("code", flat=True)
        .distinct()
    )
    return list(codes)


def user_has_permission(user, tenant, permission_code: str) -> bool:
    if not user or not user.is_authenticated or not tenant:
        return False
    return Permission.objects.filter(
        code=permission_code,
        role_permissions__role__user_assignments__user=user,
        role_permissions__role__user_assignments__tenant=tenant,
        role_permissions__role__is_active=True,
    ).exists()
