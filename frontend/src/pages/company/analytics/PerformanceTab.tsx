import React from "react";
import {
  AnalyticsBarChart,
  AnalyticsPieChart,
  ChartCard,
} from "../../../components/analytics/AnalyticsWidgets";

export const PerformanceTab: React.FC<{
  data: any;
  loading: boolean;
  error?: string;
  periodLabel: string;
}> = ({ data, loading, error, periodLabel }) => {
  if (!loading && data && data.available === false) {
    return (
      <div className="r2s-card p-4 text-center text-muted small">
        <div className="fw-semibold mb-1">Performance &amp; Training Modules Not Configured</div>
        <div>{data.reason}</div>
      </div>
    );
  }

  const perf = data?.performance || {};
  const lms = data?.training || {};

  return (
    <div className="row g-4">
      <div className="col-lg-6">
        <ChartCard
          title="Report 31 · Employee Performance Distribution"
          subtitle={
            perf.used_self_fallback_count
              ? `Rating brackets (${perf.used_self_fallback_count} pending manager reviews using self rating)`
              : `Manager rating distribution · ${periodLabel}`
          }
          loading={loading}
          error={error}
          unavailableReason={perf.available === false ? "Performance module is not enabled in your subscription plan." : undefined}
          empty={!perf.rating_distribution?.some((r: any) => r.count > 0)}
        >
          <AnalyticsBarChart
            data={perf.rating_distribution || []}
            xKey="bracket"
            bars={[{ key: "count", name: "Employees", color: "#4F46E5" }]}
          />
        </ChartCard>
      </div>

      <div className="col-lg-6">
        <ChartCard
          title="Report 32 · Department Performance Comparison"
          subtitle="Average manager rating per department (consistent numeric scale)"
          loading={loading}
          error={error}
          unavailableReason={perf.available === false ? "Performance module is not enabled in your subscription plan." : undefined}
          empty={!perf.department_performance?.length}
        >
          <AnalyticsBarChart
            data={perf.department_performance || []}
            xKey="department"
            bars={[{ key: "avg_rating", name: "Avg Manager Rating", color: "#0D9488" }]}
          />
        </ChartCard>
      </div>

      <div className="col-lg-6">
        <ChartCard
          title="Report 33 · Appraisal Completion Status"
          subtitle="Completed vs Pending vs Overdue (cycle end date passed)"
          loading={loading}
          error={error}
          unavailableReason={perf.available === false ? "Performance module is not enabled in your subscription plan." : undefined}
          empty={!perf.appraisal_completion?.some((r: any) => r.count > 0)}
        >
          <AnalyticsPieChart data={perf.appraisal_completion || []} nameKey="status" valueKey="count" donut />
        </ChartCard>
      </div>

      <div className="col-lg-6">
        <ChartCard
          title="Report 34 · Training Completion Analysis (LMS)"
          subtitle={`Assigned vs Completed vs Overdue training enrollments · ${periodLabel}`}
          loading={loading}
          error={error}
          unavailableReason={lms.available === false ? "Learning (LMS) module is not enabled in your subscription plan." : undefined}
          empty={!lms.training_completion?.some((r: any) => r.count > 0)}
        >
          <AnalyticsBarChart
            data={lms.training_completion || []}
            xKey="status"
            bars={[{ key: "count", name: "Enrollments", color: "#2563EB" }]}
          />
        </ChartCard>
      </div>
    </div>
  );
};
