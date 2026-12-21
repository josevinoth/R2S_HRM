import React, { useState } from "react";
import {
  AnalyticsAreaChart,
  AnalyticsBarChart,
  AnalyticsLineChart,
  AnalyticsPieChart,
  AnalyticsStackedBarChart,
  ChartCard,
} from "../../../components/analytics/AnalyticsWidgets";

export const PayrollTab: React.FC<{
  data: any;
  loading: boolean;
  error?: string;
  periodLabel: string;
}> = ({ data, loading, error, periodLabel }) => {
  const [compKind, setCompKind] = useState<"earnings" | "deductions">("earnings");

  if (!loading && error) {
    return (
      <div className="r2s-card p-4 text-center text-danger small">
        <div className="fw-semibold mb-1">Payroll Analytics Access Restricted</div>
        <div>{error}</div>
      </div>
    );
  }

  if (!loading && data && data.available === false) {
    return (
      <div className="r2s-card p-4 text-center text-muted small">
        <div className="fw-semibold mb-1">Payroll Module Not Configured</div>
        <div>{data.reason}</div>
      </div>
    );
  }

  const componentsList =
    compKind === "earnings"
      ? data?.component_breakdown?.earnings || []
      : data?.component_breakdown?.deductions || [];

  return (
    <div className="row g-4">
      <div className="col-lg-6">
        <ChartCard
          title="Report 20 · Monthly Gross vs Net Payroll"
          subtitle={`Finalized payroll runs only (Approved / Paid / Locked) · ${periodLabel}`}
          loading={loading}
          error={error}
          empty={!data?.monthly_gross_vs_net?.length}
        >
          <AnalyticsLineChart
            data={data?.monthly_gross_vs_net || []}
            xKey="period"
            isCurrency
            lines={[
              { key: "gross", name: "Gross Earnings (₹)", color: "#2563EB" },
              { key: "net", name: "Net Pay (₹)", color: "#059669" },
            ]}
          />
        </ChartCard>
      </div>

      <div className="col-lg-6">
        <ChartCard
          title="Report 21 · Department-wise Payroll Cost"
          subtitle="Gross Pay, Net Pay & Total Employer Cost (incl. Employer PF/ESI/LWF/Gratuity)"
          loading={loading}
          error={error}
          empty={!data?.department_payroll_cost?.length}
        >
          <AnalyticsBarChart
            data={data?.department_payroll_cost || []}
            xKey="department"
            isCurrency
            bars={[
              { key: "gross", name: "Gross (₹)", color: "#2563EB" },
              { key: "net", name: "Net (₹)", color: "#0D9488" },
              { key: "employer_cost", name: "Employer Cost (₹)", color: "#4F46E5" },
            ]}
          />
        </ChartCard>
      </div>

      <div className="col-lg-6">
        <ChartCard
          title="Report 22 · Salary Component Breakdown"
          subtitle={`Finalized payslip ${compKind} breakdown`}
          loading={loading}
          error={error}
          empty={componentsList.length === 0}
          rightSlot={
            <div className="btn-group btn-group-sm">
              <button type="button" className={`btn ${compKind === "earnings" ? "btn-primary" : "btn-outline-secondary"}`} onClick={() => setCompKind("earnings")}>
                Earnings
              </button>
              <button type="button" className={`btn ${compKind === "deductions" ? "btn-primary" : "btn-outline-secondary"}`} onClick={() => setCompKind("deductions")}>
                Deductions
              </button>
            </div>
          }
        >
          <AnalyticsPieChart data={componentsList} nameKey="component" valueKey="amount" donut isCurrency />
        </ChartCard>
      </div>

      <div className="col-lg-6">
        <ChartCard
          title="Report 23 · Monthly Payroll Expense Trend"
          subtitle="Gross Salary + Employer Statutory Contributions (INR)"
          loading={loading}
          error={error}
          empty={!data?.monthly_expense_trend?.length}
        >
          <AnalyticsAreaChart
            data={data?.monthly_expense_trend || []}
            xKey="period"
            isCurrency
            areas={[{ key: "total_expense", name: "Total Payroll Expense (₹)", color: "#4F46E5" }]}
          />
        </ChartCard>
      </div>

      <div className="col-lg-6">
        <ChartCard
          title="Report 24 · Payroll Deductions Breakdown"
          subtitle="Monthly employee deductions across EPF, ESI, PT, TDS & Loan/LWF"
          loading={loading}
          error={error}
          empty={!data?.deductions_breakdown?.length}
        >
          <AnalyticsStackedBarChart
            data={data?.deductions_breakdown || []}
            xKey="period"
            isCurrency
            bars={[
              { key: "pf", name: "EPF", color: "#2563EB" },
              { key: "tds", name: "TDS", color: "#E11D48" },
              { key: "professional_tax", name: "Prof. Tax", color: "#D97706" },
              { key: "esi", name: "ESI", color: "#0D9488" },
              { key: "other_deductions", name: "LWF / Loans", color: "#64748B" },
            ]}
          />
        </ChartCard>
      </div>

      <div className="col-lg-6">
        <ChartCard
          title="Report 25 · Overtime Payment Analysis"
          subtitle={periodLabel}
          loading={loading}
          error={error}
          unavailableReason={data?.overtime_payment?.reason || "Overtime payment tracking is not configured."}
        >
          <div />
        </ChartCard>
      </div>
    </div>
  );
};
