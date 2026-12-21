import React from "react";
import {
  CalendarCheck,
  IndianRupee,
  TrendingDown,
  UserCheck,
  UserMinus,
  UserPlus,
  Users,
  UserX,
} from "lucide-react";
import {
  AnalyticsBarChart,
  AnalyticsLineChart,
  AnalyticsPieChart,
  ChartCard,
  KpiCard,
  KpiItem,
} from "../../../components/analytics/AnalyticsWidgets";

const KPI_ICONS: Record<string, React.ReactNode> = {
  active_employees: <Users size={20} />,
  present_today: <UserCheck size={20} />,
  absent_today: <UserX size={20} />,
  on_leave_today: <CalendarCheck size={20} />,
  new_joiners: <UserPlus size={20} />,
  employees_exited: <UserMinus size={20} />,
  monthly_gross_payroll: <IndianRupee size={20} />,
  attrition_rate: <TrendingDown size={20} />,
};

export const OverviewTab: React.FC<{
  data: any;
  loading: boolean;
  error?: string;
  periodLabel: string;
}> = ({ data, loading, error, periodLabel }) => {
  const kpis: KpiItem[] = data?.kpis || [];

  return (
    <div className="d-flex flex-column gap-4">
      {error && <div className="alert alert-danger py-2 small mb-0">{error}</div>}

      <div className="row g-3">
        {loading && kpis.length === 0
          ? Array.from({ length: 8 }).map((_, i) => (
              <div className="col-sm-6 col-xl-3" key={i}>
                <div className="r2s-stat-card placeholder-glow p-3" style={{ minHeight: 112 }}>
                  <span className="placeholder col-7 mb-2 rounded" />
                  <span className="placeholder col-4 d-block rounded" style={{ height: 28 }} />
                </div>
              </div>
            ))
          : kpis.map((item) => (
              <div className="col-sm-6 col-xl-3" key={item.key}>
                <KpiCard item={item} icon={KPI_ICONS[item.key] || <Users size={20} />} />
              </div>
            ))}
      </div>

      <div className="row g-4">
        <div className="col-lg-6">
          <ChartCard
            title="Headcount by Department"
            subtitle={`Active headcount · ${periodLabel}`}
            loading={loading && !data}
            error={error}
            empty={!data?.headcount_by_department?.length}
          >
            <AnalyticsBarChart
              data={data?.headcount_by_department || []}
              xKey="department"
              bars={[{ key: "count", name: "Active Employees", color: "#2563EB" }]}
            />
          </ChartCard>
        </div>

        <div className="col-lg-6">
          <ChartCard
            title="Workforce Gender Snapshot"
            subtitle="Based on recorded employee gender (no inference)"
            loading={loading && !data}
            error={error}
            empty={!data?.gender_distribution?.length}
          >
            <AnalyticsPieChart
              data={data?.gender_distribution || []}
              nameKey="gender"
              valueKey="count"
              donut
            />
          </ChartCard>
        </div>

        <div className="col-12">
          <ChartCard
            title="Monthly Joining vs Exit Trend"
            subtitle={`Reporting window: ${periodLabel}`}
            loading={loading && !data}
            error={error}
            empty={!data?.joining_vs_attrition?.length}
          >
            <AnalyticsLineChart
              data={data?.joining_vs_attrition || []}
              xKey="month"
              lines={[
                { key: "joined", name: "New Joiners", color: "#059669" },
                { key: "exited", name: "Exited Employees", color: "#E11D48" },
              ]}
            />
          </ChartCard>
        </div>
      </div>
    </div>
  );
};
