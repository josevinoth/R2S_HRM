from datetime import timedelta
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.attendance.models import AttendanceLog, Holiday
from apps.audit.services import AuditService
from apps.employees.models import Employee
from apps.leaves.models import LeaveBalance, LeaveRequest, LeaveType
from apps.notifications.services import NotificationService


class LeaveService:
    @staticmethod
    def calculate_leave_days(tenant, start_date, end_date, is_half_day: bool = False) -> Decimal:
        if end_date < start_date:
            raise ValidationError("End date cannot be before start date.")
        if is_half_day:
            if start_date != end_date:
                raise ValidationError("Half-day leave must have the same start and end date.")
            return Decimal("0.50")

        holidays = set(
            Holiday.objects.filter(
                tenant=tenant, date__gte=start_date, date__lte=end_date
            ).values_list("date", flat=True)
        )
        days = 0
        cur = start_date
        while cur <= end_date:
            # Exclude Saturday(5)/Sunday(6) and company holidays
            if cur.weekday() not in (5, 6) and cur not in holidays:
                days += 1
            cur += timedelta(days=1)

        if days == 0:
            raise ValidationError("Selected dates contain only weekends or holidays.")
        return Decimal(str(days)).quantize(Decimal("0.01"))

    @staticmethod
    def get_or_create_balance(tenant, employee: Employee, leave_type: LeaveType, year: int) -> LeaveBalance:
        bal, _ = LeaveBalance.objects.get_or_create(
            tenant=tenant,
            employee=employee,
            leave_type=leave_type,
            year=year,
            defaults={"allocated": leave_type.annual_quota},
        )
        return bal

    @staticmethod
    @transaction.atomic
    def allocate_year_balances(tenant, year: int) -> int:
        employees = Employee.objects.filter(tenant=tenant).exclude(
            employment_status__in=[Employee.EmploymentStatus.TERMINATED, Employee.EmploymentStatus.INACTIVE]
        )
        leave_types = LeaveType.objects.filter(tenant=tenant, is_active=True)
        created_count = 0
        for emp in employees:
            for lt in leave_types:
                _, created = LeaveBalance.objects.get_or_create(
                    tenant=tenant,
                    employee=emp,
                    leave_type=lt,
                    year=year,
                    defaults={"allocated": lt.annual_quota},
                )
                if created:
                    created_count += 1
        return created_count

    @staticmethod
    @transaction.atomic
    def submit_request(
        *,
        tenant,
        employee: Employee,
        leave_type: LeaveType,
        start_date,
        end_date,
        is_half_day: bool,
        reason: str,
        performed_by=None,
        request=None,
    ) -> LeaveRequest:
        total_days = LeaveService.calculate_leave_days(tenant, start_date, end_date, is_half_day)
        balance = LeaveService.get_or_create_balance(tenant, employee, leave_type, start_date.year)

        if balance.available < total_days:
            raise ValidationError(
                f"Insufficient {leave_type.name} balance. Available: {balance.available}, Requested: {total_days}."
            )

        leave_req = LeaveRequest.objects.create(
            tenant=tenant,
            employee=employee,
            leave_type=leave_type,
            start_date=start_date,
            end_date=end_date,
            is_half_day=is_half_day,
            total_days=total_days,
            reason=reason,
            status=LeaveRequest.Status.PENDING,
        )
        balance.pending += total_days
        balance.save(update_fields=["pending", "updated_at"])

        AuditService.log(
            action="LEAVE_REQUEST_SUBMITTED",
            module="Leaves",
            user=performed_by,
            tenant=tenant,
            request=request,
            record_reference=str(leave_req.id),
            success=True,
            details={"leave_type": leave_type.code, "days": str(total_days)},
        )
        return leave_req

    @staticmethod
    @transaction.atomic
    def review_request(
        *,
        tenant,
        leave_req: LeaveRequest,
        reviewer,
        approve: bool,
        rejection_reason: str = "",
        request=None,
    ) -> LeaveRequest:
        if leave_req.status != LeaveRequest.Status.PENDING:
            raise ValidationError("Leave request has already been processed.")

        balance = LeaveService.get_or_create_balance(
            tenant, leave_req.employee, leave_req.leave_type, leave_req.start_date.year
        )
        balance.pending = max(Decimal("0.00"), balance.pending - leave_req.total_days)

        if approve:
            balance.used += leave_req.total_days
            leave_req.status = LeaveRequest.Status.APPROVED
            leave_req.approved_by = reviewer
            leave_req.approved_at = timezone.now()

            # Mark attendance logs as On Leave
            cur = leave_req.start_date
            while cur <= leave_req.end_date:
                if cur.weekday() not in (5, 6):
                    AttendanceLog.objects.update_or_create(
                        tenant=tenant,
                        employee=leave_req.employee,
                        attendance_date=cur,
                        defaults={
                            "status": AttendanceLog.Status.HALF_DAY
                            if leave_req.is_half_day
                            else AttendanceLog.Status.ON_LEAVE,
                            "remarks": f"Approved {leave_req.leave_type.name}",
                        },
                    )
                cur += timedelta(days=1)
        else:
            leave_req.status = LeaveRequest.Status.REJECTED
            leave_req.approved_by = reviewer
            leave_req.approved_at = timezone.now()
            leave_req.rejection_reason = rejection_reason

        balance.save(update_fields=["pending", "used", "updated_at"])
        leave_req.save(
            update_fields=["status", "approved_by", "approved_at", "rejection_reason", "updated_at"]
        )

        if leave_req.employee.user:
            NotificationService.create_in_app(
                user=leave_req.employee.user,
                tenant=tenant,
                title=f"Leave Request {leave_req.status}",
                message=f"Your {leave_req.leave_type.name} ({leave_req.start_date} to {leave_req.end_date}) was {leave_req.status.lower()}.",
                category="Alert",
            )

        AuditService.log(
            action="LEAVE_REQUEST_" + ("APPROVED" if approve else "REJECTED"),
            module="Leaves",
            user=reviewer,
            tenant=tenant,
            request=request,
            record_reference=str(leave_req.id),
            success=True,
        )
        return leave_req
