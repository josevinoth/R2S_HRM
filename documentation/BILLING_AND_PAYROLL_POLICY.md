# R2S HRMS Cloud — Billing Employee-Count & Indian Payroll Foundation Policy

## 1. Billable Employee-Count Policy
- Implemented via `apps.subscriptions.models.BillableEmployeePolicy` and `SubscriptionService.get_billable_employee_count(tenant)`.
- **Default Billable Statuses**: `Active` and `Notice Period`.
- **Non-Billable Statuses**: `Draft`, `Inactive`, `Terminated`.
- Policies can be customized globally (`tenant=None`) or overridden per tenant without code changes.
- All financial calculations use Python `Decimal` with `ROUND_HALF_UP` (never floating-point).

## 2. Indian Payroll Foundation (Phase 4 Preparation)
- Implemented via `StatutoryConfiguration`, `SalaryComponent`, and `SalaryStructure` in `apps.core.models`.
- Supports `PF`, `ESI`, `PT`, `TDS`, `LWF`, `GRATUITY`, and `BONUS` with `state`, `financial_year`, `effective_from`, `effective_to`, and JSON `config_data`.
- No statutory rates or tax slabs are hardcoded in application code.
