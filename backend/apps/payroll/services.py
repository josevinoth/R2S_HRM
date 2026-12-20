import calendar
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, Optional

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.attendance.models import AttendanceLog
from apps.audit.services import AuditService
from apps.core.models import SalaryRecord, StatutoryConfiguration
from apps.employees.models import Employee
from apps.notifications.services import NotificationService
from apps.payroll.models import (
    EmployeeCompensation,
    EmployeeLoan,
    LoanRepayment,
    PayrollRun,
    Payslip,
    TaxDeclaration,
)


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def get_financial_year(on_date: date) -> str:
    if on_date.month >= 4:
        return f"{on_date.year}-{on_date.year + 1}"
    return f"{on_date.year - 1}-{on_date.year}"


class PayrollService:
    @staticmethod
    @transaction.atomic
    def seed_indian_statutory_defaults(
        tenant, financial_year: str = "2026-2027", effective_from: date = None
    ) -> int:
        eff = effective_from or date(2026, 4, 1)
        defaults = [
            {
                "statutory_type": StatutoryConfiguration.StatutoryType.PF,
                "state": "ALL",
                "config_data": {
                    "employee_rate": "0.12",
                    "employer_rate": "0.12",
                    "wage_ceiling": "15000.00",
                    "cap_at_ceiling": True,
                },
            },
            {
                "statutory_type": StatutoryConfiguration.StatutoryType.ESI,
                "state": "ALL",
                "config_data": {
                    "employee_rate": "0.0075",
                    "employer_rate": "0.0325",
                    "gross_ceiling": "21000.00",
                },
            },
            {
                "statutory_type": StatutoryConfiguration.StatutoryType.PT,
                "state": "Maharashtra",
                "config_data": {
                    "slabs": [
                        {"min": "0", "max": "7500", "tax": "0"},
                        {"min": "7501", "max": "10000", "tax": "175"},
                        {"min": "10001", "max": "99999999", "tax": "200"},
                    ],
                    "february_tax": "300",
                },
            },
            {
                "statutory_type": StatutoryConfiguration.StatutoryType.PT,
                "state": "Karnataka",
                "config_data": {
                    "slabs": [
                        {"min": "0", "max": "24999", "tax": "0"},
                        {"min": "25000", "max": "99999999", "tax": "200"},
                    ],
                },
            },
            {
                "statutory_type": StatutoryConfiguration.StatutoryType.TDS,
                "state": "ALL",
                "config_data": {
                    "new_regime": {
                        "standard_deduction": "75000",
                        "rebate_limit": "1200000",
                        "cess_rate": "0.04",
                        "slabs": [
                            {"min": "0", "max": "400000", "rate": "0"},
                            {"min": "400001", "max": "800000", "rate": "0.05"},
                            {"min": "800001", "max": "1200000", "rate": "0.10"},
                            {"min": "1200001", "max": "1600000", "rate": "0.15"},
                            {"min": "1600001", "max": "2000000", "rate": "0.20"},
                            {"min": "2000001", "max": "2400000", "rate": "0.25"},
                            {"min": "2400001", "max": "999999999", "rate": "0.30"},
                        ],
                    },
                    "old_regime": {
                        "standard_deduction": "50000",
                        "rebate_limit": "500000",
                        "cess_rate": "0.04",
                        "slabs": [
                            {"min": "0", "max": "250000", "rate": "0"},
                            {"min": "250001", "max": "500000", "rate": "0.05"},
                            {"min": "500001", "max": "1000000", "rate": "0.20"},
                            {"min": "1000001", "max": "999999999", "rate": "0.30"},
                        ],
                    },
                },
            },
            {
                "statutory_type": StatutoryConfiguration.StatutoryType.LWF,
                "state": "Maharashtra",
                "config_data": {
                    "employee_amount": "25.00",
                    "employer_amount": "75.00",
                    "applicable_months": [6, 12],
                },
            },
            {
                "statutory_type": StatutoryConfiguration.StatutoryType.GRATUITY,
                "state": "ALL",
                "config_data": {"rate_on_basic": "0.0481"},
            },
            {
                "statutory_type": StatutoryConfiguration.StatutoryType.BONUS,
                "state": "ALL",
                "config_data": {"rate_on_basic": "0.0833", "basic_ceiling": "21000.00"},
            },
        ]

        count = 0
        for item in defaults:
            _, created = StatutoryConfiguration.objects.update_or_create(
                tenant=tenant,
                statutory_type=item["statutory_type"],
                state=item["state"],
                financial_year=financial_year,
                defaults={
                    "effective_from": eff,
                    "config_data": item["config_data"],
                    "is_active": True,
                },
            )
            if created:
                count += 1
        return count

    @staticmethod
    def get_statutory_rule(
        tenant, statutory_type: str, state: str, on_date: date
    ) -> Optional[Dict]:
        qs = (
            StatutoryConfiguration.objects.filter(
                tenant=tenant,
                statutory_type=statutory_type,
                is_active=True,
                effective_from__lte=on_date,
            )
            .filter(Q(effective_to__isnull=True) | Q(effective_to__gte=on_date))
            .order_by("-effective_from")
        )
        exact = qs.filter(state__iexact=state).first() if state else None
        if exact:
            return exact.config_data
        fallback = qs.filter(state__iexact="ALL").first()
        return fallback.config_data if fallback else None

    @staticmethod
    def _compute_progressive_tds(
        *,
        annual_gross: Decimal,
        regime: str,
        tds_cfg: Optional[Dict],
        declaration: Optional[TaxDeclaration],
    ) -> Decimal:
        if not tds_cfg:
            return Decimal("0.00")

        key = "old_regime" if regime == SalaryRecord.TaxRegime.OLD else "new_regime"
        rcfg = tds_cfg.get(key)
        if not rcfg:
            return Decimal("0.00")

        std_ded = Decimal(str(rcfg.get("standard_deduction", "0")))
        exemptions = Decimal("0.00")
        if regime == SalaryRecord.TaxRegime.OLD and declaration:
            exemptions = (
                declaration.section_80c
                + declaration.section_80d
                + declaration.hra_rent_annual
                + declaration.nps_80ccd
                + declaration.other_exemptions
            )

        taxable = max(Decimal("0.00"), annual_gross - std_ded - exemptions)
        rebate_limit = Decimal(str(rcfg.get("rebate_limit", "0")))
        if taxable <= rebate_limit:
            return Decimal("0.00")

        annual_tax = Decimal("0.00")
        for slab in rcfg.get("slabs", []):
            s_min = Decimal(str(slab["min"]))
            s_max = Decimal(str(slab["max"]))
            rate = Decimal(str(slab["rate"]))
            if taxable > s_min:
                lower = max(Decimal("0.00"), s_min - Decimal("1")) if s_min > 0 else Decimal("0.00")
                upper = min(taxable, s_max)
                band = max(Decimal("0.00"), upper - lower)
                annual_tax += band * rate

        cess_rate = Decimal(str(rcfg.get("cess_rate", "0")))
        annual_tax = annual_tax * (Decimal("1.00") + cess_rate)
        return _q2(annual_tax / Decimal("12"))

    @staticmethod
    def _compute_lop_days(tenant, employee: Employee, month: int, year: int) -> Decimal:
        logs = AttendanceLog.objects.filter(
            tenant=tenant,
            employee=employee,
            attendance_date__year=year,
            attendance_date__month=month,
        )
        lop = Decimal("0.00")
        for log in logs:
            if log.status == AttendanceLog.Status.ABSENT:
                lop += Decimal("1.00")
            elif log.status == AttendanceLog.Status.HALF_DAY:
                lop += Decimal("0.50")
        return lop

    @staticmethod
    def calculate_employee_payslip(
        *,
        tenant,
        comp: EmployeeCompensation,
        month: int,
        year: int,
        pay_date: date,
        working_days: int,
    ) -> dict:
        lop_days = PayrollService._compute_lop_days(tenant, comp.employee, month, year)
        wd_dec = Decimal(str(working_days))
        paid_days = max(Decimal("0.00"), wd_dec - lop_days)
        factor = paid_days / wd_dec if wd_dec > 0 else Decimal("1.00")

        basic = _q2(comp.basic_monthly * factor)
        hra = _q2(comp.hra_monthly * factor)
        special = _q2(comp.special_allowance_monthly * factor)
        other = _q2(comp.other_allowances_monthly * factor)
        gross = basic + hra + special + other

        # 1. PF (from DB StatutoryConfiguration)
        pf_emp = Decimal("0.00")
        pf_er = Decimal("0.00")
        if comp.pf_applicable:
            pf_cfg = PayrollService.get_statutory_rule(
                tenant, StatutoryConfiguration.StatutoryType.PF, comp.work_state, pay_date
            )
            if pf_cfg:
                ceiling = Decimal(str(pf_cfg.get("wage_ceiling", "15000")))
                pf_wage = min(basic, ceiling) if pf_cfg.get("cap_at_ceiling", True) else basic
                pf_emp = _q2(pf_wage * Decimal(str(pf_cfg.get("employee_rate", "0"))))
                pf_er = _q2(pf_wage * Decimal(str(pf_cfg.get("employer_rate", "0"))))

        # 2. ESI (from DB StatutoryConfiguration)
        esi_emp = Decimal("0.00")
        esi_er = Decimal("0.00")
        if comp.esi_applicable:
            esi_cfg = PayrollService.get_statutory_rule(
                tenant, StatutoryConfiguration.StatutoryType.ESI, comp.work_state, pay_date
            )
            if esi_cfg:
                gross_ceiling = Decimal(str(esi_cfg.get("gross_ceiling", "21000")))
                if comp.monthly_gross_fixed <= gross_ceiling:
                    esi_emp = _q2(gross * Decimal(str(esi_cfg.get("employee_rate", "0"))))
                    esi_er = _q2(gross * Decimal(str(esi_cfg.get("employer_rate", "0"))))

        # 3. Professional Tax (state-specific from DB StatutoryConfiguration)
        pt = Decimal("0.00")
        if comp.pt_applicable:
            pt_cfg = PayrollService.get_statutory_rule(
                tenant, StatutoryConfiguration.StatutoryType.PT, comp.work_state, pay_date
            )
            if pt_cfg:
                if month == 2 and "february_tax" in pt_cfg and gross > Decimal("10000"):
                    pt = _q2(Decimal(str(pt_cfg["february_tax"])))
                else:
                    for slab in pt_cfg.get("slabs", []):
                        if Decimal(str(slab["min"])) <= gross <= Decimal(str(slab["max"])):
                            pt = _q2(Decimal(str(slab["tax"])))
                            break

        # 4. LWF (state & month specific from DB StatutoryConfiguration)
        lwf_emp = Decimal("0.00")
        lwf_er = Decimal("0.00")
        if comp.lwf_applicable:
            lwf_cfg = PayrollService.get_statutory_rule(
                tenant, StatutoryConfiguration.StatutoryType.LWF, comp.work_state, pay_date
            )
            if lwf_cfg and month in lwf_cfg.get("applicable_months", []):
                lwf_emp = _q2(Decimal(str(lwf_cfg.get("employee_amount", "0"))))
                lwf_er = _q2(Decimal(str(lwf_cfg.get("employer_amount", "0"))))

        # 5. TDS (from DB StatutoryConfiguration + TaxDeclaration)
        fy = get_financial_year(pay_date)
        tds_cfg = PayrollService.get_statutory_rule(
            tenant, StatutoryConfiguration.StatutoryType.TDS, comp.work_state, pay_date
        )
        declaration = TaxDeclaration.objects.filter(
            tenant=tenant, employee=comp.employee, financial_year=fy
        ).first()
        regime = declaration.tax_regime if declaration else comp.tax_regime
        annual_projected_gross = comp.monthly_gross_fixed * Decimal("12")
        tds = PayrollService._compute_progressive_tds(
            annual_gross=annual_projected_gross,
            regime=regime,
            tds_cfg=tds_cfg,
            declaration=declaration,
        )

        # 6. Gratuity & Bonus accruals (from DB StatutoryConfiguration)
        grat_cfg = PayrollService.get_statutory_rule(
            tenant, StatutoryConfiguration.StatutoryType.GRATUITY, comp.work_state, pay_date
        )
        gratuity = (
            _q2(basic * Decimal(str(grat_cfg.get("rate_on_basic", "0"))))
            if grat_cfg
            else Decimal("0.00")
        )

        bonus_cfg = PayrollService.get_statutory_rule(
            tenant, StatutoryConfiguration.StatutoryType.BONUS, comp.work_state, pay_date
        )
        bonus = Decimal("0.00")
        if bonus_cfg:
            b_ceil = Decimal(str(bonus_cfg.get("basic_ceiling", "21000")))
            if basic <= b_ceil:
                bonus = _q2(basic * Decimal(str(bonus_cfg.get("rate_on_basic", "0"))))

        # 7. Active Employee Loans / Advances EMI recovery
        active_loans = list(
            EmployeeLoan.objects.filter(
                tenant=tenant,
                employee=comp.employee,
                status=EmployeeLoan.Status.ACTIVE,
                outstanding_balance__gt=Decimal("0.00"),
                start_deduction_date__lte=pay_date,
            ).order_by("id")
        )
        loan_recovery = Decimal("0.00")
        for loan in active_loans:
            emi = min(loan.monthly_emi, loan.outstanding_balance)
            loan_recovery += emi
        loan_recovery = _q2(loan_recovery)

        total_deductions = pf_emp + esi_emp + pt + tds + lwf_emp + loan_recovery
        net_pay = max(Decimal("0.00"), gross - total_deductions)

        ded_breakdown = {
            "Provident Fund (EPF)": str(pf_emp),
            "ESI": str(esi_emp),
            "Professional Tax": str(pt),
            "TDS (Income Tax)": str(tds),
            "Labour Welfare Fund": str(lwf_emp),
        }
        if loan_recovery > Decimal("0.00"):
            ded_breakdown["Loan / Advance EMI"] = str(loan_recovery)

        return {
            "working_days": wd_dec,
            "paid_days": paid_days,
            "lop_days": lop_days,
            "gross_earnings": gross,
            "pf_employee": pf_emp,
            "pf_employer": pf_er,
            "esi_employee": esi_emp,
            "esi_employer": esi_er,
            "professional_tax": pt,
            "tds": tds,
            "lwf_employee": lwf_emp,
            "lwf_employer": lwf_er,
            "gratuity_accrual": gratuity,
            "bonus_accrual": bonus,
            "loan_recovery": loan_recovery,
            "total_deductions": total_deductions,
            "net_pay": net_pay,
            "earnings_breakdown": {
                "Basic": str(basic),
                "HRA": str(hra),
                "Special Allowance": str(special),
                "Other Allowances": str(other),
            },
            "deductions_breakdown": ded_breakdown,
            "employer_breakdown": {
                "Employer PF": str(pf_er),
                "Employer ESI": str(esi_er),
                "Employer LWF": str(lwf_er),
                "Gratuity Accrual": str(gratuity),
                "Bonus Accrual": str(bonus),
            },
        }

    @staticmethod
    @transaction.atomic
    def process_payroll(*, tenant, month: int, year: int, performed_by=None, request=None) -> PayrollRun:
        days_in_month = calendar.monthrange(year, month)[1]
        pay_date = date(year, month, days_in_month)
        fy = get_financial_year(pay_date)

        run, _ = PayrollRun.objects.get_or_create(
            tenant=tenant,
            month=month,
            year=year,
            defaults={"financial_year": fy, "pay_date": pay_date, "total_days": days_in_month},
        )
        if run.status in (PayrollRun.Status.PAID, PayrollRun.Status.LOCKED):
            raise ValidationError(f"Payroll run for {month}/{year} is already {run.status} and cannot be reprocessed.")

        comps = EmployeeCompensation.objects.select_related("employee").filter(
            tenant=tenant,
            is_active=True,
            effective_from__lte=pay_date,
            employee__employment_status__in=[
                Employee.EmploymentStatus.ACTIVE,
                Employee.EmploymentStatus.PROBATION,
                Employee.EmploymentStatus.NOTICE_PERIOD,
            ],
        )

        # Reverse any prior loan repayments for this run before reprocessing
        for prev_rep in LoanRepayment.objects.filter(tenant=tenant, payroll_run=run).select_related("loan"):
            ln = prev_rep.loan
            ln.outstanding_balance = _q2(ln.outstanding_balance + prev_rep.amount)
            if ln.outstanding_balance > Decimal("0.00") and ln.status == EmployeeLoan.Status.CLOSED:
                ln.status = EmployeeLoan.Status.ACTIVE
            ln.save(update_fields=["outstanding_balance", "status", "updated_at"])
        LoanRepayment.objects.filter(tenant=tenant, payroll_run=run).delete()

        Payslip.objects.filter(tenant=tenant, payroll_run=run).delete()

        tot_gross = Decimal("0.00")
        tot_ded = Decimal("0.00")
        tot_net = Decimal("0.00")
        tot_er = Decimal("0.00")
        emp_count = 0

        for comp in comps:
            calc = PayrollService.calculate_employee_payslip(
                tenant=tenant,
                comp=comp,
                month=month,
                year=year,
                pay_date=pay_date,
                working_days=days_in_month,
            )
            Payslip.objects.create(
                tenant=tenant,
                payroll_run=run,
                employee=comp.employee,
                **calc,
            )
            if calc["loan_recovery"] > Decimal("0.00"):
                active_loans = EmployeeLoan.objects.filter(
                    tenant=tenant,
                    employee=comp.employee,
                    status=EmployeeLoan.Status.ACTIVE,
                    outstanding_balance__gt=Decimal("0.00"),
                    start_deduction_date__lte=pay_date,
                ).order_by("id")
                for loan in active_loans:
                    emi = min(loan.monthly_emi, loan.outstanding_balance)
                    if emi <= Decimal("0.00"):
                        continue
                    LoanRepayment.objects.create(
                        tenant=tenant,
                        loan=loan,
                        payroll_run=run,
                        month=month,
                        year=year,
                        amount=emi,
                        payment_date=pay_date,
                        source="Payroll EMI",
                    )
                    loan.outstanding_balance = _q2(loan.outstanding_balance - emi)
                    if loan.outstanding_balance <= Decimal("0.00"):
                        loan.outstanding_balance = Decimal("0.00")
                        loan.status = EmployeeLoan.Status.CLOSED
                    loan.save(update_fields=["outstanding_balance", "status", "updated_at"])

            tot_gross += calc["gross_earnings"]
            tot_ded += calc["total_deductions"]
            tot_net += calc["net_pay"]
            tot_er += calc["pf_employer"] + calc["esi_employer"] + calc["lwf_employer"]
            emp_count += 1

        run.total_employees = emp_count
        run.total_gross = tot_gross
        run.total_deductions = tot_ded
        run.total_net_pay = tot_net
        run.total_employer_contributions = tot_er
        run.status = PayrollRun.Status.PROCESSED
        run.processed_by = performed_by
        run.processed_at = timezone.now()
        run.save()

        AuditService.log(
            action="PAYROLL_PROCESSED",
            module="Payroll",
            user=performed_by,
            tenant=tenant,
            request=request,
            record_reference=f"{year}-{month:02d}",
            success=True,
            details={"month": month, "year": year, "employees_processed": emp_count},
        )
        return run

    @staticmethod
    @transaction.atomic
    def approve_payroll(*, tenant, run: PayrollRun, approver, request=None) -> PayrollRun:
        if run.status != PayrollRun.Status.PROCESSED:
            raise ValidationError("Only Processed payroll runs can be approved.")
        run.status = PayrollRun.Status.APPROVED
        run.approved_by = approver
        run.approved_at = timezone.now()
        run.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])

        Payslip.objects.filter(tenant=tenant, payroll_run=run).update(is_published=True)

        for ps in run.payslips.select_related("employee__user").all():
            if ps.employee.user:
                NotificationService.create_in_app(
                    user=ps.employee.user,
                    tenant=tenant,
                    title=f"Payslip Published ({run.month:02d}/{run.year})",
                    message=f"Your payslip for {run.month:02d}/{run.year} has been approved and published.",
                    category="Account",
                )

        AuditService.log(
            action="PAYROLL_APPROVED",
            module="Payroll",
            user=approver,
            tenant=tenant,
            request=request,
            record_reference=f"{run.year}-{run.month:02d}",
            success=True,
        )
        return run

    @staticmethod
    def build_statutory_report(run: PayrollRun, report_type: str) -> dict:
        payslips = run.payslips.select_related("employee").all()
        rows = []
        total_employee_share = Decimal("0.00")
        total_employer_share = Decimal("0.00")

        for ps in payslips:
            emp = ps.employee
            if report_type == "PF":
                e_amt, r_amt = ps.pf_employee, ps.pf_employer
            elif report_type == "ESI":
                e_amt, r_amt = ps.esi_employee, ps.esi_employer
            elif report_type == "PT":
                e_amt, r_amt = ps.professional_tax, Decimal("0.00")
            elif report_type == "TDS":
                e_amt, r_amt = ps.tds, Decimal("0.00")
            elif report_type == "LWF":
                e_amt, r_amt = ps.lwf_employee, ps.lwf_employer
            else:
                e_amt, r_amt = ps.net_pay, Decimal("0.00")

            total_employee_share += e_amt
            total_employer_share += r_amt
            rows.append(
                {
                    "employee_code": emp.employee_code,
                    "employee_name": emp.full_name,
                    "uan_number": emp.uan_number,
                    "esic_number": emp.esic_number,
                    "gross_earnings": str(ps.gross_earnings),
                    "employee_amount": str(e_amt),
                    "employer_amount": str(r_amt),
                    "total": str(e_amt + r_amt),
                }
            )

        return {
            "report_type": report_type,
            "month": run.month,
            "year": run.year,
            "total_employee_amount": str(total_employee_share),
            "total_employer_amount": str(total_employer_share),
            "grand_total": str(total_employee_share + total_employer_share),
            "rows": rows,
        }
