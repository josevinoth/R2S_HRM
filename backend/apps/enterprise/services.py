from decimal import Decimal, ROUND_HALF_UP
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.audit.services import AuditService
from apps.employees.models import Employee, EmployeeLifecycleEvent
from apps.enterprise.models import Asset, ExitRequest
from apps.leaves.models import LeaveBalance
from apps.payroll.models import EmployeeCompensation


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class ExitService:
    @staticmethod
    @transaction.atomic
    def submit_resignation(
        *,
        tenant,
        employee: Employee,
        resignation_date,
        last_working_day,
        notice_period_days: int,
        reason: str,
        performed_by=None,
        request=None,
    ) -> ExitRequest:
        if last_working_day < resignation_date:
            raise ValidationError("Last working day cannot be before resignation date.")

        exit_req = ExitRequest.objects.create(
            tenant=tenant,
            employee=employee,
            resignation_date=resignation_date,
            last_working_day=last_working_day,
            notice_period_days=notice_period_days,
            reason=reason,
            status=ExitRequest.Status.SUBMITTED,
        )

        employee.employment_status = Employee.EmploymentStatus.NOTICE_PERIOD
        employee.exit_date = last_working_day
        employee.exit_reason = reason
        employee.save(update_fields=["employment_status", "exit_date", "exit_reason", "updated_at"])

        EmployeeLifecycleEvent.objects.create(
            tenant=tenant,
            employee=employee,
            event_type=EmployeeLifecycleEvent.EventType.RESIGNED,
            effective_date=resignation_date,
            new_value=Employee.EmploymentStatus.NOTICE_PERIOD,
            remarks=reason,
            recorded_by=performed_by,
        )

        AuditService.log(
            action="EXIT_RESIGNATION_SUBMITTED",
            module="Offboarding",
            user=performed_by,
            tenant=tenant,
            request=request,
            record_reference=employee.employee_code,
            success=True,
        )
        return exit_req

    @staticmethod
    @transaction.atomic
    def approve_and_settle(
        *,
        tenant,
        exit_req: ExitRequest,
        reviewer,
        gratuity_amount: Decimal = Decimal("0.00"),
        deductions_amount: Decimal = Decimal("0.00"),
        settlement_remarks: str = "",
        request=None,
    ) -> ExitRequest:
        emp = exit_req.employee
        unreturned = Asset.objects.filter(
            tenant=tenant, assigned_to=emp, status=Asset.Status.ASSIGNED
        ).count()
        if unreturned > 0:
            raise ValidationError(
                f"Cannot settle F&F: {unreturned} company asset(s) are still assigned to {emp.full_name}. Return all assets first."
            )

        # Calculate leave encashment from available paid leave balances
        year = exit_req.last_working_day.year
        paid_balances = LeaveBalance.objects.select_related("leave_type").filter(
            tenant=tenant, employee=emp, year=year, leave_type__is_paid=True
        )
        encashable_days = sum((max(Decimal("0.00"), b.available) for b in paid_balances), Decimal("0.00"))

        comp = EmployeeCompensation.objects.filter(tenant=tenant, employee=emp, is_active=True).first()
        daily_basic = _q2(comp.basic_monthly / Decimal("26")) if comp else Decimal("0.00")
        leave_encashment = _q2(encashable_days * daily_basic)

        net_payable = max(Decimal("0.00"), leave_encashment + gratuity_amount - deductions_amount)

        exit_req.approved_by = reviewer
        exit_req.clearance_completed = True
        exit_req.leave_encashment_amount = leave_encashment
        exit_req.gratuity_amount = gratuity_amount
        exit_req.deductions_amount = deductions_amount
        exit_req.fnf_net_payable = net_payable
        exit_req.settlement_remarks = settlement_remarks
        exit_req.status = ExitRequest.Status.SETTLED
        exit_req.save()

        emp.employment_status = Employee.EmploymentStatus.TERMINATED
        emp.exit_date = exit_req.last_working_day
        emp.save(update_fields=["employment_status", "exit_date", "updated_at"])

        EmployeeLifecycleEvent.objects.create(
            tenant=tenant,
            employee=emp,
            event_type=EmployeeLifecycleEvent.EventType.TERMINATED,
            effective_date=exit_req.last_working_day,
            new_value="Settled",
            remarks=f"F&F Settled (Leave Encashment: {leave_encashment})",
            recorded_by=reviewer,
        )

        AuditService.log(
            action="EXIT_FNF_SETTLED",
            module="Offboarding",
            user=reviewer,
            tenant=tenant,
            request=request,
            record_reference=emp.employee_code,
            success=True,
        )
        return exit_req
