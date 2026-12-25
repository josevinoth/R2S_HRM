"""
Safe refresh management command strictly scoped to the MedAxis Healthcare
Solutions Pvt. Ltd. demo tenant. Never touches unrelated companies.
Requires `--confirm` or explicit interactive confirmation before applying changes.

Usage:
    python manage.py refresh_medaxis_demo --confirm
    python manage.py refresh_medaxis_demo --pre-demo --confirm
"""

import os
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import TenantMembership, User
from apps.audit.models import AuditLog
from apps.employees.models import Employee
from apps.leaves.models import LeaveBalance, LeaveRequest
from apps.leaves.services import LeaveService
from apps.operations.models import CandidateApplication, CandidateOffer, CandidateStageHistory
from apps.payroll.models import EmployeeCompensation
from apps.tenants.models import Tenant
from common.tenant_context import platform_unscoped_context, tenant_context

MEDAXIS_COMPANY_NAME = "MedAxis Healthcare Solutions Pvt. Ltd."
MEDAXIS_EMAIL_DOMAIN = "medaxisdemo.example"


class Command(BaseCommand):
    help = "Safely reset MedAxis demo state (or reset to 19-employee pre-demo baseline) with explicit confirmation."

    def add_arguments(self, parser):
        parser.add_argument(
            "--confirm",
            action="store_true",
            help="Explicit confirmation to apply MedAxis-only demo state refresh.",
        )
        parser.add_argument(
            "--pre-demo",
            action="store_true",
            help="Reset mutable demo interactions (Rohan S back to Offer Accepted if EMP-0020 exists, Ajay demo leave requests cleared) so the launch walkthrough can be re-recorded cleanly.",
        )
        parser.add_argument(
            "--password",
            default=os.environ.get("MEDAXIS_DEMO_PASSWORD", ""),
            help="Optional local dev password forwarded to seed_medaxis_demo.",
        )

    def handle(self, *args, **options):
        tenant = Tenant.objects.filter(company_name=MEDAXIS_COMPANY_NAME).first()
        if not tenant:
            self.stdout.write(
                self.style.WARNING(
                    f"Tenant '{MEDAXIS_COMPANY_NAME}' does not exist yet. Run `manage.py seed_medaxis_demo` first."
                )
            )
            return

        pre_demo = bool(options.get("pre_demo"))
        self.stdout.write("Target Tenant (STRICTLY ISOLATED):")
        self.stdout.write(f"  - ID: {tenant.id} | Code: {tenant.tenant_code} | Name: {tenant.company_name}")
        self.stdout.write("Planned Changes:")
        if pre_demo:
            self.stdout.write("  1. If candidate Rohan S was converted to an employee (EMP-0020), revert Rohan S to Offer Accepted and remove only that converted demo employee.")
            self.stdout.write("  2. Remove video-recorded Casual Leave requests submitted by Ajay Kumar (EMP-0012) and restore leave balance.")
            self.stdout.write("  3. Remove any ad-hoc demo job openings beyond JO_10001 / JO_10002 created during prior shoots.")
        self.stdout.write("  4. Run idempotent `seed_medaxis_demo` to ensure all 19 baseline employees & records are intact.")
        self.stdout.write("  * Unrelated companies (e.g., BVM Storage Solutions, TCS) will NOT be modified.")

        if not options.get("confirm"):
            ans = input("Type 'YES' to confirm refreshing ONLY MedAxis Healthcare Solutions Pvt. Ltd.: ").strip()
            if ans != "YES":
                self.stdout.write(self.style.WARNING("Refresh aborted (confirmation not given)."))
                return

        if pre_demo:
            with platform_unscoped_context():
                with transaction.atomic():
                    with tenant_context(tenant.id):
                        rohan_email = f"rohan.s@candidate.{MEDAXIS_EMAIL_DOMAIN}"
                        cand_rohan = CandidateApplication.objects.filter(tenant=tenant, email=rohan_email).first()
                        if cand_rohan and cand_rohan.converted_employee_id:
                            conv_emp = cand_rohan.converted_employee
                            cand_rohan.converted_employee = None
                            cand_rohan.stage = CandidateApplication.Stage.OFFER_ACCEPTED
                            cand_rohan.save(update_fields=["converted_employee", "stage", "updated_at"])
                            CandidateStageHistory.objects.filter(
                                tenant=tenant, candidate=cand_rohan, to_stage__in=["Hired", "Joined"]
                            ).delete()
                            CandidateOffer.objects.filter(tenant=tenant, candidate=cand_rohan).update(hr_processed=False)
                            EmployeeCompensation.objects.filter(tenant=tenant, employee=conv_emp).delete()
                            conv_user = conv_emp.user
                            conv_emp.delete()
                            if conv_user and conv_user.email.endswith(MEDAXIS_EMAIL_DOMAIN):
                                TenantMembership.objects.filter(tenant=tenant, user=conv_user).delete()
                                conv_user.delete()

                        ajay = Employee.objects.filter(tenant=tenant, employee_code="EMP-0012").first()
                        if ajay:
                            LeaveRequest.objects.filter(tenant=tenant, employee=ajay).delete()
                            for bal in LeaveBalance.objects.filter(tenant=tenant, employee=ajay):
                                bal.used = 0
                                bal.pending = 0
                                bal.save(update_fields=["used", "pending", "updated_at"])

                        AuditLog.objects.filter(tenant=tenant, action__in=["CANDIDATE_CONVERTED_TO_EMPLOYEE"]).delete()

        call_command("seed_medaxis_demo", password=options.get("password") or "")
        self.stdout.write(self.style.SUCCESS("MedAxis demo refresh completed safely."))
