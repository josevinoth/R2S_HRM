from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.attendance.models import (
    AttendanceLog,
    AttendanceRegularization,
    EmployeeShiftAssignment,
    Shift,
)
from apps.audit.services import AuditService


class AttendanceService:
    @staticmethod
    def get_employee_shift(tenant, employee, on_date):
        assignment = (
            EmployeeShiftAssignment.objects.select_related("shift")
            .filter(
                tenant=tenant,
                employee=employee,
                is_active=True,
                effective_from__lte=on_date,
            )
            .filter(Q(effective_to__isnull=True) | Q(effective_to__gte=on_date))
            .order_by("-effective_from")
            .first()
        )
        if assignment:
            return assignment.shift
        return Shift.objects.filter(tenant=tenant, is_default=True, is_active=True).first()

    @staticmethod
    def _compute_work_hours(check_in: datetime, check_out: datetime) -> Decimal:
        seconds = max(0.0, (check_out - check_in).total_seconds())
        hours = Decimal(str(seconds)) / Decimal("3600")
        return hours.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @staticmethod
    @transaction.atomic
    def punch_in(
        *,
        tenant,
        employee,
        source: str = AttendanceLog.Source.WEB,
        latitude=None,
        longitude=None,
        now_dt: datetime = None,
        performed_by=None,
        request=None,
    ) -> AttendanceLog:
        now = now_dt or timezone.localtime()
        today = now.date()

        existing = AttendanceLog.objects.filter(
            tenant=tenant, employee=employee, attendance_date=today
        ).first()
        if existing and existing.check_in is not None:
            raise ValidationError("Already punched in for today.")

        shift = AttendanceService.get_employee_shift(tenant, employee, today)
        is_late = False
        late_minutes = 0
        status_val = AttendanceLog.Status.PRESENT

        if shift:
            shift_start_dt = timezone.make_aware(
                datetime.combine(today, shift.start_time), timezone.get_current_timezone()
            ) if timezone.is_aware(now) else datetime.combine(today, shift.start_time)
            grace_cutoff = shift_start_dt + timedelta(minutes=shift.grace_minutes)
            if now > grace_cutoff:
                is_late = True
                late_minutes = int((now - shift_start_dt).total_seconds() // 60)
                status_val = AttendanceLog.Status.LATE

        log, _ = AttendanceLog.objects.update_or_create(
            tenant=tenant,
            employee=employee,
            attendance_date=today,
            defaults={
                "shift": shift,
                "check_in": now,
                "status": status_val,
                "is_late": is_late,
                "late_minutes": late_minutes,
                "source": source,
                "latitude": latitude,
                "longitude": longitude,
            },
        )
        AuditService.log(
            action="ATTENDANCE_PUNCH_IN",
            module="Attendance",
            user=performed_by,
            tenant=tenant,
            request=request,
            record_reference=f"{employee.employee_code}:{today}",
            success=True,
        )
        return log

    @staticmethod
    @transaction.atomic
    def punch_out(
        *,
        tenant,
        employee,
        now_dt: datetime = None,
        performed_by=None,
        request=None,
    ) -> AttendanceLog:
        now = now_dt or timezone.localtime()
        today = now.date()
        log = AttendanceLog.objects.filter(
            tenant=tenant, employee=employee, attendance_date=today
        ).first()
        if not log or not log.check_in:
            raise ValidationError("No active punch-in found for today.")
        if log.check_out is not None:
            raise ValidationError("Already punched out for today.")

        hours = AttendanceService._compute_work_hours(log.check_in, now)
        log.check_out = now
        log.work_hours = hours
        if log.shift and hours < log.shift.half_day_hours:
            log.status = AttendanceLog.Status.HALF_DAY
        log.save(update_fields=["check_out", "work_hours", "status", "updated_at"])

        AuditService.log(
            action="ATTENDANCE_PUNCH_OUT",
            module="Attendance",
            user=performed_by,
            tenant=tenant,
            request=request,
            record_reference=f"{employee.employee_code}:{today}",
            success=True,
        )
        return log

    @staticmethod
    @transaction.atomic
    def review_regularization(
        *,
        tenant,
        reg: AttendanceRegularization,
        reviewer,
        approve: bool,
        remarks: str = "",
        request=None,
    ) -> AttendanceRegularization:
        if reg.status != AttendanceRegularization.Status.PENDING:
            raise ValidationError("Regularization request has already been reviewed.")

        reg.status = (
            AttendanceRegularization.Status.APPROVED
            if approve
            else AttendanceRegularization.Status.REJECTED
        )
        reg.reviewed_by = reviewer
        reg.reviewed_at = timezone.now()
        reg.review_remarks = remarks
        reg.save(update_fields=["status", "reviewed_by", "reviewed_at", "review_remarks", "updated_at"])

        if approve:
            hours = AttendanceService._compute_work_hours(
                reg.requested_check_in, reg.requested_check_out
            )
            shift = AttendanceService.get_employee_shift(tenant, reg.employee, reg.attendance_date)
            AttendanceLog.objects.update_or_create(
                tenant=tenant,
                employee=reg.employee,
                attendance_date=reg.attendance_date,
                defaults={
                    "shift": shift,
                    "check_in": reg.requested_check_in,
                    "check_out": reg.requested_check_out,
                    "work_hours": hours,
                    "status": AttendanceLog.Status.PRESENT,
                    "is_late": False,
                    "late_minutes": 0,
                    "source": AttendanceLog.Source.REGULARIZED,
                    "remarks": f"Regularized: {reg.reason}",
                },
            )

        AuditService.log(
            action="ATTENDANCE_REGULARIZATION_" + ("APPROVED" if approve else "REJECTED"),
            module="Attendance",
            user=reviewer,
            tenant=tenant,
            request=request,
            record_reference=str(reg.id),
            success=True,
        )
        return reg
