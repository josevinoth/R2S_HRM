from rest_framework import serializers
from apps.payroll.models import (
    EmployeeCompensation,
    EmployeeLoan,
    LoanRepayment,
    PayrollRun,
    Payslip,
    RoleCompensationTemplate,
    TaxDeclaration,
)


class RoleCompensationTemplateSerializer(serializers.ModelSerializer):
    designation_title = serializers.CharField(source="designation.title", read_only=True)
    designation_code = serializers.CharField(source="designation.code", read_only=True)
    department_name = serializers.CharField(source="designation.department.name", read_only=True, default=None)
    monthly_gross_fixed = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = RoleCompensationTemplate
        fields = [
            "id", "designation", "designation_title", "designation_code", "department_name",
            "salary_structure", "ctc_annual", "basic_monthly", "hra_monthly",
            "conveyance_monthly", "special_allowance_monthly", "other_allowances_monthly",
            "monthly_gross_fixed", "variable_pay_annual", "joining_bonus",
            "tax_regime", "work_state", "pf_applicable", "esi_applicable",
            "pt_applicable", "lwf_applicable", "notes", "is_active", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class EmployeeCompensationSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)
    monthly_gross_fixed = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = EmployeeCompensation
        fields = [
            "id", "employee", "employee_code", "employee_name", "salary_structure",
            "ctc_annual", "basic_monthly", "hra_monthly", "special_allowance_monthly",
            "other_allowances_monthly", "monthly_gross_fixed", "tax_regime",
            "work_state", "effective_from", "pf_applicable", "esi_applicable",
            "pt_applicable", "lwf_applicable", "is_active", "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class TaxDeclarationSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)

    class Meta:
        model = TaxDeclaration
        fields = [
            "id", "employee", "employee_name", "financial_year", "tax_regime",
            "section_80c", "section_80d", "hra_rent_annual", "nps_80ccd",
            "other_exemptions", "status", "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class PayrollRunSerializer(serializers.ModelSerializer):
    class Meta:
        model = PayrollRun
        fields = [
            "id", "month", "year", "financial_year", "pay_date", "total_days",
            "status", "total_employees", "total_gross", "total_deductions",
            "total_net_pay", "total_employer_contributions", "processed_at",
            "approved_at", "remarks", "created_at",
        ]


class PayslipSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)
    month = serializers.IntegerField(source="payroll_run.month", read_only=True)
    year = serializers.IntegerField(source="payroll_run.year", read_only=True)

    class Meta:
        model = Payslip
        fields = [
            "id", "payroll_run", "month", "year", "employee", "employee_code",
            "employee_name", "working_days", "paid_days", "lop_days",
            "gross_earnings", "pf_employee", "pf_employer", "esi_employee",
            "esi_employer", "professional_tax", "tds", "lwf_employee",
            "lwf_employer", "gratuity_accrual", "bonus_accrual", "loan_recovery",
            "total_deductions", "net_pay", "earnings_breakdown",
            "deductions_breakdown", "employer_breakdown", "is_published", "created_at",
        ]


class LoanRepaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoanRepayment
        fields = ["id", "loan", "payroll_run", "month", "year", "amount", "payment_date", "source"]


class EmployeeLoanSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)
    repayments = LoanRepaymentSerializer(many=True, read_only=True)

    class Meta:
        model = EmployeeLoan
        fields = [
            "id", "employee", "employee_code", "employee_name", "loan_number",
            "loan_type", "principal_amount", "monthly_emi", "tenure_months",
            "outstanding_balance", "start_deduction_date", "status", "reason",
            "approved_at", "repayments", "created_at",
        ]
        read_only_fields = ["id", "loan_number", "outstanding_balance", "status", "approved_at", "created_at"]
