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
    Timesheet,
    TimesheetEntry,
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


class TimesheetService:
    @staticmethod
    def ensure_non_biometric(employee):
        if getattr(employee, "biometric_enabled", False):
            raise ValidationError(
                "Biometric attendance is enabled for this employee. Manual timesheet entry is disabled."
            )

    @staticmethod
    def recalculate_totals(timesheet: Timesheet) -> Timesheet:
        entries = list(TimesheetEntry.objects.filter(timesheet=timesheet))
        total = sum((e.hours_worked for e in entries), Decimal("0.00")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        billable = sum((e.hours_worked for e in entries if e.is_billable), Decimal("0.00")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        timesheet.total_hours = total
        timesheet.billable_hours = billable
        timesheet.save(update_fields=["total_hours", "billable_hours", "updated_at"])
        return timesheet

    @staticmethod
    @transaction.atomic
    def get_or_create_timesheet(*, tenant, employee, week_start_date, notes: str = "") -> Timesheet:
        TimesheetService.ensure_non_biometric(employee)
        week_end = week_start_date + timedelta(days=6)
        ts, created = Timesheet.objects.get_or_create(
            tenant=tenant,
            employee=employee,
            week_start_date=week_start_date,
            defaults={"week_end_date": week_end, "notes": notes},
        )
        return ts

    @staticmethod
    @transaction.atomic
    def add_entry(
        *,
        tenant,
        timesheet: Timesheet,
        work_date,
        project_name: str,
        task_description: str,
        hours_worked: Decimal,
        start_time=None,
        end_time=None,
        is_billable: bool = True,
    ) -> TimesheetEntry:
        TimesheetService.ensure_non_biometric(timesheet.employee)
        if timesheet.status not in (Timesheet.Status.DRAFT, Timesheet.Status.REJECTED):
            raise ValidationError("Only Draft or Rejected timesheets can be modified.")
        if work_date < timesheet.week_start_date or work_date > timesheet.week_end_date:
            raise ValidationError("Work date must fall within the selected timesheet week.")
        if hours_worked <= Decimal("0.00") or hours_worked > Decimal("24.00"):
            raise ValidationError("Hours worked must be between 0.01 and 24.00.")

        existing_day_hours = sum(
            (e.hours_worked for e in TimesheetEntry.objects.filter(timesheet=timesheet, work_date=work_date)),
            Decimal("0.00"),
        )
        if existing_day_hours + hours_worked > Decimal("24.00"):
            raise ValidationError("Total logged hours for a single day cannot exceed 24.00.")

        if timesheet.status == Timesheet.Status.REJECTED:
            timesheet.status = Timesheet.Status.DRAFT
            timesheet.save(update_fields=["status", "updated_at"])

        entry = TimesheetEntry.objects.create(
            tenant=tenant,
            timesheet=timesheet,
            work_date=work_date,
            project_name=project_name or "General Work",
            task_description=task_description,
            start_time=start_time,
            end_time=end_time,
            hours_worked=hours_worked,
            is_billable=is_billable,
        )
        TimesheetService.recalculate_totals(timesheet)
        return entry

    @staticmethod
    @transaction.atomic
    def remove_entry(*, timesheet: Timesheet, entry_id: int):
        if timesheet.status not in (Timesheet.Status.DRAFT, Timesheet.Status.REJECTED):
            raise ValidationError("Only Draft or Rejected timesheets can be modified.")
        deleted, _ = TimesheetEntry.objects.filter(timesheet=timesheet, pk=entry_id).delete()
        if not deleted:
            raise ValidationError("Timesheet entry not found.")
        TimesheetService.recalculate_totals(timesheet)

    @staticmethod
    @transaction.atomic
    def submit_timesheet(*, tenant, timesheet: Timesheet, performed_by=None, request=None) -> Timesheet:
        TimesheetService.ensure_non_biometric(timesheet.employee)
        if timesheet.status not in (Timesheet.Status.DRAFT, Timesheet.Status.REJECTED):
            raise ValidationError("Only Draft or Rejected timesheets can be submitted.")
        if not timesheet.entries.exists():
            raise ValidationError("Add at least one working-hour entry before submitting.")

        TimesheetService.recalculate_totals(timesheet)
        timesheet.status = Timesheet.Status.SUBMITTED
        timesheet.submitted_at = timezone.now()
        timesheet.save(update_fields=["status", "submitted_at", "updated_at"])
        AuditService.log(
            action="TIMESHEET_SUBMITTED",
            module="Attendance",
            user=performed_by,
            tenant=tenant,
            request=request,
            record_reference=f"{timesheet.employee.employee_code}:{timesheet.week_start_date}",
            success=True,
            details={"total_hours": str(timesheet.total_hours)},
        )
        return timesheet

    @staticmethod
    @transaction.atomic
    def review_timesheet(
        *,
        tenant,
        timesheet: Timesheet,
        reviewer,
        approve: bool,
        remarks: str = "",
        request=None,
    ) -> Timesheet:
        if timesheet.status != Timesheet.Status.SUBMITTED:
            raise ValidationError("Only Submitted timesheets can be reviewed.")

        timesheet.status = Timesheet.Status.APPROVED if approve else Timesheet.Status.REJECTED
        timesheet.reviewed_by = reviewer
        timesheet.reviewed_at = timezone.now()
        timesheet.review_remarks = remarks
        timesheet.save(update_fields=["status", "reviewed_by", "reviewed_at", "review_remarks", "updated_at"])

        if approve:
            daily_hours = {}
            daily_bounds = {}
            for entry in TimesheetEntry.objects.filter(timesheet=timesheet):
                daily_hours[entry.work_date] = (
                    daily_hours.get(entry.work_date, Decimal("0.00")) + entry.hours_worked
                )
                if entry.start_time and entry.end_time:
                    bounds = daily_bounds.setdefault(entry.work_date, [entry.start_time, entry.end_time])
                    if entry.start_time < bounds[0]:
                        bounds[0] = entry.start_time
                    if entry.end_time > bounds[1]:
                        bounds[1] = entry.end_time

            tz = timezone.get_current_timezone()
            for work_date, total_day in daily_hours.items():
                shift = AttendanceService.get_employee_shift(tenant, timesheet.employee, work_date)
                full_hours = shift.full_day_hours if shift else Decimal("8.00")
                status_val = (
                    AttendanceLog.Status.PRESENT
                    if total_day >= full_hours
                    else AttendanceLog.Status.HALF_DAY
                )
                bounds = daily_bounds.get(work_date)
                chk_in = timezone.make_aware(datetime.combine(work_date, bounds[0]), tz) if bounds else None
                chk_out = timezone.make_aware(datetime.combine(work_date, bounds[1]), tz) if bounds else None
                AttendanceLog.objects.update_or_create(
                    tenant=tenant,
                    employee=timesheet.employee,
                    attendance_date=work_date,
                    defaults={
                        "shift": shift,
                        "check_in": chk_in,
                        "check_out": chk_out,
                        "work_hours": total_day.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
                        "status": status_val,
                        "is_late": False,
                        "late_minutes": 0,
                        "source": AttendanceLog.Source.TIMESHEET,
                        "remarks": f"Timesheet approved ({total_day}h)",
                    },
                )

        AuditService.log(
            action="TIMESHEET_" + ("APPROVED" if approve else "REJECTED"),
            module="Attendance",
            user=reviewer,
            tenant=tenant,
            request=request,
            record_reference=f"{timesheet.employee.employee_code}:{timesheet.week_start_date}",
            success=True,
        )
        return timesheet
