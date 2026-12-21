import React from "react";
import { useNavigate } from "react-router-dom";
import {
  AnalyticsBarChart,
  AnalyticsLineChart,
  AnalyticsPieChart,
  ChartCard,
} from "../../../components/analytics/AnalyticsWidgets";

export const WorkforceTab: React.FC<{
  data: any;
  loading: boolean;
  error?: string;
  periodLabel: string;
}> = ({ data, loading, error, periodLabel }) => {
  const navigate = useNavigate();

  const handleDeptDrillDown = (entry: any) => {
    const deptId = entry?.department_id ?? entry?.payload?.department_id;
    if (data?.can_drill_down && deptId) {
      navigate(`/company/employees?department=${deptId}`);
    }
  };

  return (
    <div className="row g-4">
      <div className="col-lg-6">
        <ChartCard
          title="Report 1 · Headcount by Department"
          subtitle={
            data?.can_drill_down
              ? `Click any bar to drill down to Employee Directory · ${periodLabel}`
              : `Active employees as of reporting end date · ${periodLabel}`
          }
          loading={loading}
          error={error}
          empty={!data?.headcount_by_department?.length}
        >
          <AnalyticsBarChart
            data={data?.headcount_by_department || []}
            xKey="department"
            bars={[{ key: "count", name: "Employees", color: "#2563EB" }]}
            onBarClick={data?.can_drill_down ? handleDeptDrillDown : undefined}
          />
        </ChartCard>
      </div>

      <div className="col-lg-6">
        <ChartCard
          title="Report 2 · Employee Gender Distribution"
          subtitle="Grouped by recorded employee gender (Unknown / Not Specified included)"
          loading={loading}
          error={error}
          empty={!data?.gender_distribution?.length}
        >
          <AnalyticsPieChart data={data?.gender_distribution || []} nameKey="gender" valueKey="count" donut />
        </ChartCard>
      </div>

      <div className="col-lg-6">
        <ChartCard
          title="Report 3 · Employment Type Distribution"
          subtitle="Active workforce by employment contract type"
          loading={loading}
          error={error}
          empty={!data?.employment_type_distribution?.length}
        >
          <AnalyticsPieChart data={data?.employment_type_distribution || []} nameKey="employment_type" valueKey="count" />
        </ChartCard>
      </div>

      <div className="col-lg-6">
        <ChartCard
          title="Report 7 · Branch-wise Employee Distribution"
          subtitle="Active employees across company branches"
          loading={loading}
          error={error}
          empty={!data?.branch_distribution?.length}
        >
          <AnalyticsBarChart
            data={data?.branch_distribution || []}
            xKey="branch"
            bars={[{ key: "count", name: "Active Employees", color: "#0D9488" }]}
          />
        </ChartCard>
      </div>

      <div className="col-lg-6">
        <ChartCard
          title="Report 4 · Monthly Employee Joining Trend"
          subtitle={`Based on Date of Joining · ${periodLabel}`}
          loading={loading}
          error={error}
          empty={!data?.joining_trend?.length}
        >
          <AnalyticsLineChart
            data={data?.joining_trend || []}
            xKey="month"
            lines={[{ key: "count", name: "New Joiners", color: "#059669" }]}
          />
        </ChartCard>
      </div>

      <div className="col-lg-6">
        <ChartCard
          title="Report 5 · Employee Attrition Trend"
          subtitle={`Based on Exit Date · ${periodLabel}`}
          loading={loading}
          error={error}
          empty={!data?.attrition_trend?.length}
        >
          <AnalyticsLineChart
            data={data?.attrition_trend || []}
            xKey="month"
            lines={[{ key: "count", name: "Exited Employees", color: "#E11D48" }]}
          />
        </ChartCard>
      </div>

      <div className="col-lg-6">
        <ChartCard
          title="Report 6 · Employee Experience Distribution"
          subtitle={`Completed tenure as of period end${data?.excluded_missing_doj ? ` (${data.excluded_missing_doj} missing DOJ excluded)` : ""}`}
          loading={loading}
          error={error}
          empty={!data?.experience_distribution?.some((r: any) => r.count > 0)}
        >
          <AnalyticsBarChart
            data={data?.experience_distribution || []}
            xKey="bracket"
            horizontal
            bars={[{ key: "count", name: "Employees", color: "#4F46E5" }]}
          />
        </ChartCard>
      </div>

      <div className="col-lg-6">
        <ChartCard
          title="Report 8 · Employee Age Distribution"
          subtitle={`Calculated from Date of Birth${data?.excluded_missing_dob ? ` (${data.excluded_missing_dob} missing DOB excluded)` : ""}`}
          loading={loading}
          error={error}
          empty={!data?.age_distribution?.some((r: any) => r.count > 0)}
        >
          <AnalyticsBarChart
            data={data?.age_distribution || []}
            xKey="bracket"
            bars={[{ key: "count", name: "Employees", color: "#7C3AED" }]}
          />
        </ChartCard>
      </div>
    </div>
  );
};
