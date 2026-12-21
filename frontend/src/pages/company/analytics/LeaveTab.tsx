import React from "react";
import {
  AnalyticsBarChart,
  AnalyticsLineChart,
  AnalyticsPieChart,
  ChartCard,
  PaginatedAnalyticsTable,
} from "../../../components/analytics/AnalyticsWidgets";

export const LeaveTab: React.FC<{
  data: any;
  loading: boolean;
  error?: string;
  periodLabel: string;
  page: number;
  onPageChange: (p: number) => void;
}> = ({ data, loading, error, periodLabel, page, onPageChange }) => {
  if (!loading && data && data.available === false) {
    return (
      <div className="r2s-card p-4 text-center text-muted small">
        <div className="fw-semibold mb-1">Leave Module Not Configured</div>
        <div>{data.reason}</div>
      </div>
    );
  }

  const util = data?.leave_utilization;

  return (
    <div className="row g-4">
      <div className="col-lg-6">
        <ChartCard
          title="Report 15 · Leave Utilization"
          subtitle={util ? `Leave Year ${util.year} · Entitled: ${util.total_entitled} days` : "Annual leave pool"}
          loading={loading}
          error={error}
          empty={!util || util.total_entitled === 0}
        >
          <AnalyticsPieChart data={util?.breakdown || []} nameKey="label" valueKey="days" donut />
        </ChartCard>
      </div>

      <div className="col-lg-6">
        <ChartCard
          title="Report 19 · Leave Type Distribution"
          subtitle={`Approved leave days only · ${periodLabel}`}
          loading={loading}
          error={error}
          empty={!data?.leave_type_distribution?.length}
        >
          <AnalyticsPieChart data={data?.leave_type_distribution || []} nameKey="leave_type" valueKey="days" />
        </ChartCard>
      </div>

      <div className="col-lg-6">
        <ChartCard
          title="Report 16 · Department-wise Leave Usage"
          subtitle={`Approved leave days aggregated by department · ${periodLabel}`}
          loading={loading}
          error={error}
          empty={!data?.department_leave_usage?.length}
        >
          <AnalyticsBarChart
            data={data?.department_leave_usage || []}
            xKey="department"
            bars={[{ key: "days", name: "Approved Days", color: "#0284C7" }]}
          />
        </ChartCard>
      </div>

      <div className="col-lg-6">
        <ChartCard
          title="Report 17 · Monthly Leave Trend"
          subtitle={`Approved vs Requested days (excludes Rejected/Cancelled) · ${periodLabel}`}
          loading={loading}
          error={error}
          empty={!data?.monthly_leave_trend?.length}
        >
          <AnalyticsLineChart
            data={data?.monthly_leave_trend || []}
            xKey="month"
            lines={[
              { key: "approved_days", name: "Approved Days", color: "#059669" },
              { key: "requested_days", name: "Requested (Excl. Rejected)", color: "#2563EB" },
            ]}
          />
        </ChartCard>
      </div>

      <div className="col-12">
        <ChartCard
          title="Report 18 · Leave Balance Summary"
          subtitle="Employee-level leave entitlements (Allocated + Carried Forward), Used & Available"
          loading={loading}
          error={error}
          empty={false}
        >
          <PaginatedAnalyticsTable
            columns={[
              { key: "employee_id", label: "Employee ID" },
              { key: "employee_name", label: "Employee Name" },
              { key: "department", label: "Department" },
              { key: "leave_type", label: "Leave Type" },
              { key: "entitled", label: "Entitled", align: "end" },
              { key: "used", label: "Used", align: "end" },
              { key: "available", label: "Available", align: "end" },
            ]}
            rows={data?.balance_summary?.results || []}
            page={data?.balance_summary?.page || page}
            totalPages={data?.balance_summary?.total_pages || 1}
            totalCount={data?.balance_summary?.total || 0}
            onPageChange={onPageChange}
            emptyText="No leave balances found for the selected filters."
          />
        </ChartCard>
      </div>
    </div>
  );
};
