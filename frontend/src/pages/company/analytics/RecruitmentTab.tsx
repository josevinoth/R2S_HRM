import React from "react";
import { Clock } from "lucide-react";
import {
  AnalyticsBarChart,
  AnalyticsLineChart,
  ChartCard,
} from "../../../components/analytics/AnalyticsWidgets";
import { StatCard } from "../../../components/StatCard";

export const RecruitmentTab: React.FC<{
  data: any;
  loading: boolean;
  error?: string;
  periodLabel: string;
}> = ({ data, loading, error, periodLabel }) => {
  if (!loading && error) {
    return (
      <div className="r2s-card p-4 text-center text-danger small">
        <div className="fw-semibold mb-1">Recruitment Analytics Access Restricted</div>
        <div>{error}</div>
      </div>
    );
  }

  if (!loading && data && data.available === false) {
    return (
      <div className="r2s-card p-4 text-center text-muted small">
        <div className="fw-semibold mb-1">Recruitment Module Not Configured</div>
        <div>{data.reason}</div>
      </div>
    );
  }

  const tth = data?.average_time_to_hire;

  return (
    <div className="d-flex flex-column gap-4">
      <div className="row g-3">
        <div className="col-md-4">
          <StatCard
            title="Report 30 · Average Time to Hire"
            value={tth?.days !== null && tth?.days !== undefined ? `${tth.days} days` : "N/A"}
            subtitle={
              tth?.sample_size
                ? `${tth.sample_size} converted hire(s) · Calendar days (${tth.definition})`
                : "No converted hires with valid joining dates in period"
            }
            icon={<Clock size={20} />}
            accentClass="bg-info-subtle text-info-emphasis"
          />
        </div>
      </div>

      <div className="row g-4">
        <div className="col-lg-6">
          <ChartCard
            title="Report 26 · Recruitment Pipeline Funnel"
            subtitle={data?.pipeline_note || `Current candidate distribution · ${periodLabel}`}
            loading={loading}
            error={error}
            empty={!data?.recruitment_funnel?.length}
          >
            <AnalyticsBarChart
              data={data?.recruitment_funnel || []}
              xKey="stage"
              horizontal
              bars={[{ key: "count", name: "Candidates", color: "#7C3AED" }]}
            />
          </ChartCard>
        </div>

        <div className="col-lg-6">
          <ChartCard
            title="Report 27 · Monthly Hiring Trend"
            subtitle={`Converted hires grouped by Employee Date of Joining · ${periodLabel}`}
            loading={loading}
            error={error}
            empty={!data?.monthly_hiring_trend?.some((r: any) => r.hires > 0)}
          >
            <AnalyticsLineChart
              data={data?.monthly_hiring_trend || []}
              xKey="month"
              lines={[{ key: "hires", name: "Hires Joined", color: "#059669" }]}
            />
          </ChartCard>
        </div>

        <div className="col-lg-6">
          <ChartCard
            title="Report 28 · Department-wise Hiring"
            subtitle={`Converted hires by requisition department · ${periodLabel}`}
            loading={loading}
            error={error}
            empty={!data?.department_hiring?.length}
          >
            <AnalyticsBarChart
              data={data?.department_hiring || []}
              xKey="department"
              bars={[{ key: "hires", name: "Hires", color: "#2563EB" }]}
            />
          </ChartCard>
        </div>

        <div className="col-lg-6">
          <ChartCard
            title="Report 29 · Candidate Source Analysis"
            subtitle={periodLabel}
            loading={loading}
            error={error}
            unavailableReason={data?.candidate_source?.reason || "Candidate source field is not configured."}
          >
            <div />
          </ChartCard>
        </div>
      </div>
    </div>
  );
};
