import React, { useState } from "react";
import { CalendarCheck, CheckCircle2, Users, UserX } from "lucide-react";
import {
  AnalyticsBarChart,
  AnalyticsLineChart,
  ChartCard,
  PaginatedAnalyticsTable,
} from "../../../components/analytics/AnalyticsWidgets";
import { StatCard } from "../../../components/StatCard";

export const AttendanceTab: React.FC<{
  data: any;
  loading: boolean;
  error?: string;
  periodLabel: string;
  page: number;
  onPageChange: (p: number) => void;
}> = ({ data, loading, error, periodLabel, page, onPageChange }) => {
  const [lateMode, setLateMode] = useState<"month" | "department">("month");

  if (!loading && data && data.available === false) {
    return (
      <div className="r2s-card p-4 text-center text-muted small">
        <div className="fw-semibold mb-1">Attendance Module Not Configured</div>
        <div>{data.reason}</div>
      </div>
    );
  }

  const ov = data?.today_overview || {};
  const lateData =
    lateMode === "month"
      ? data?.late_arrival_analysis?.by_month || []
      : data?.late_arrival_analysis?.by_department || [];

  return (
    <div className="d-flex flex-column gap-4">
      {/* Report 9 */}
      <div className="r2s-card p-3">
        <div className="d-flex flex-wrap justify-content-between align-items-center mb-3">
          <div>
            <h6 className="fw-bold mb-0">Report 9 · Attendance Overview ({ov.reporting_date || "Reporting Date"})</h6>
            <div className="text-muted" style={{ fontSize: "0.75rem" }}>
              Denominator uses eligible scheduled employees ({ov.scheduled ?? 0}), excluding holidays &amp; shift weekly offs
            </div>
          </div>
          <span className="badge text-bg-primary fs-6">
            Attendance: {ov.attendance_percentage !== null && ov.attendance_percentage !== undefined ? `${ov.attendance_percentage}%` : "N/A"}
          </span>
        </div>

        <div className="row g-3">
          <div className="col-sm-6 col-xl-3">
            <StatCard title="Scheduled Eligible" value={ov.scheduled ?? "—"} icon={<Users size={18} />} />
          </div>
          <div className="col-sm-6 col-xl-3">
            <StatCard title="Present" value={ov.present ?? "—"} icon={<CheckCircle2 size={18} />} accentClass="bg-success-subtle text-success" />
          </div>
          <div className="col-sm-6 col-xl-3">
            <StatCard title="Absent" value={ov.absent ?? "—"} icon={<UserX size={18} />} accentClass="bg-danger-subtle text-danger" />
          </div>
          <div className="col-sm-6 col-xl-3">
            <StatCard title="On Approved Leave" value={ov.on_leave ?? "—"} icon={<CalendarCheck size={18} />} accentClass="bg-info-subtle text-info-emphasis" />
          </div>
        </div>
      </div>

      <div className="row g-4">
        <div className="col-lg-6">
          <ChartCard
            title="Report 10 · Monthly Attendance Trend (%)"
            subtitle={`Present / Eligible Scheduled Employee-Days · ${periodLabel}`}
            loading={loading}
            error={error}
            empty={!data?.monthly_attendance_trend?.some((r: any) => r.attendance_percentage !== null)}
          >
            <AnalyticsLineChart
              data={(data?.monthly_attendance_trend || []).filter((r: any) => r.attendance_percentage !== null)}
              xKey="month"
              isPercent
              lines={[{ key: "attendance_percentage", name: "Attendance %", color: "#0D9488" }]}
            />
          </ChartCard>
        </div>

        <div className="col-lg-6">
          <ChartCard
            title="Report 11 · Department-wise Attendance (%)"
            subtitle="Based on eligible scheduled employee-days per department"
            loading={loading}
            error={error}
            empty={!data?.department_attendance?.some((r: any) => r.attendance_percentage !== null)}
          >
            <AnalyticsBarChart
              data={(data?.department_attendance || []).filter((r: any) => r.attendance_percentage !== null)}
              xKey="department"
              isPercent
              bars={[{ key: "attendance_percentage", name: "Attendance %", color: "#2563EB" }]}
            />
          </ChartCard>
        </div>

        <div className="col-lg-6">
          <ChartCard
            title="Report 12 · Late Arrival Analysis"
            subtitle="Counted against assigned shift start time + grace minutes"
            loading={loading}
            error={error}
            empty={lateData.length === 0}
            rightSlot={
              <div className="btn-group btn-group-sm">
                <button type="button" className={`btn ${lateMode === "month" ? "btn-primary" : "btn-outline-secondary"}`} onClick={() => setLateMode("month")}>
                  By Month
                </button>
                <button type="button" className={`btn ${lateMode === "department" ? "btn-primary" : "btn-outline-secondary"}`} onClick={() => setLateMode("department")}>
                  By Dept
                </button>
              </div>
            }
          >
            <AnalyticsBarChart
              data={lateData}
              xKey={lateMode === "month" ? "month" : "department"}
              bars={[{ key: "count", name: "Late Arrivals", color: "#D97706" }]}
            />
          </ChartCard>
        </div>

        <div className="col-lg-6">
          <ChartCard
            title="Report 13 · Monthly Overtime Hours"
            subtitle={periodLabel}
            loading={loading}
            error={error}
            unavailableReason={data?.overtime_hours?.reason || "Overtime tracking is not configured."}
          >
            <div />
          </ChartCard>
        </div>

        <div className="col-12">
          <ChartCard
            title="Report 14 · Attendance Exceptions"
            subtitle="Late arrivals, missing punch-outs, early departures, half days, absences & pending regularizations"
            loading={loading}
            error={error}
            empty={false}
          >
            <PaginatedAnalyticsTable
              columns={[
                { key: "employee_id", label: "Employee ID" },
                { key: "employee_name", label: "Employee Name" },
                { key: "department", label: "Department" },
                { key: "date", label: "Date" },
                { key: "exception_type", label: "Exception Type" },
                { key: "status", label: "Status" },
              ]}
              rows={data?.exceptions?.results || []}
              page={data?.exceptions?.page || page}
              totalPages={data?.exceptions?.total_pages || 1}
              totalCount={data?.exceptions?.total || 0}
              onPageChange={onPageChange}
              emptyText="No attendance exceptions found for the selected filters."
            />
          </ChartCard>
        </div>
      </div>
    </div>
  );
};
