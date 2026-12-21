import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  BarChart3,
  Briefcase,
  CalendarDays,
  Clock,
  IndianRupee,
  LayoutGrid,
  Target,
  Users,
} from "lucide-react";
import api from "../../services/api";
import { AnalyticsFilterBar } from "../../components/analytics/AnalyticsFilterBar";
import {
  AnalyticsFilterState,
  buildFilterParams,
  downloadAnalyticsExport,
} from "../../components/analytics/formatters";
import { OverviewTab } from "./analytics/OverviewTab";
import { WorkforceTab } from "./analytics/WorkforceTab";
import { AttendanceTab } from "./analytics/AttendanceTab";
import { LeaveTab } from "./analytics/LeaveTab";
import { PayrollTab } from "./analytics/PayrollTab";
import { RecruitmentTab } from "./analytics/RecruitmentTab";
import { PerformanceTab } from "./analytics/PerformanceTab";

type TabKey = "overview" | "workforce" | "attendance" | "leave" | "payroll" | "recruitment" | "performance";

const TAB_ITEMS: Array<{ key: TabKey; label: string; icon: React.ReactNode }> = [
  { key: "overview", label: "Overview", icon: <LayoutGrid size={15} /> },
  { key: "workforce", label: "Workforce", icon: <Users size={15} /> },
  { key: "attendance", label: "Attendance", icon: <Clock size={15} /> },
  { key: "leave", label: "Leave", icon: <CalendarDays size={15} /> },
  { key: "payroll", label: "Payroll", icon: <IndianRupee size={15} /> },
  { key: "recruitment", label: "Recruitment", icon: <Briefcase size={15} /> },
  { key: "performance", label: "Performance & Training", icon: <Target size={15} /> },
];

const INITIAL_FILTERS: AnalyticsFilterState = {
  preset: "this_month",
  start_date: "",
  end_date: "",
  department: "",
  branch: "",
  employment_type: "",
};

export const HRReportsPage: React.FC = () => {
  const [meta, setMeta] = useState<any>(null);
  const [activeTab, setActiveTab] = useState<TabKey>("overview");
  const [draftFilters, setDraftFilters] = useState<AnalyticsFilterState>(INITIAL_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState<AnalyticsFilterState>(INITIAL_FILTERS);
  const [filterError, setFilterError] = useState("");
  const [exporting, setExporting] = useState(false);

  const [attPage, setAttPage] = useState(1);
  const [leavePage, setLeavePage] = useState(1);

  const [sectionData, setSectionData] = useState<Record<string, any>>({});
  const [loadingTab, setLoadingTab] = useState<boolean>(true);
  const [tabErrors, setTabErrors] = useState<Record<string, string>>({});

  useEffect(() => {
    api
      .get("/company/analytics/meta/")
      .then((res) => setMeta(res.data.data))
      .catch(() => {});
  }, []);

  const cacheKey = useMemo(() => {
    const pageToken =
      activeTab === "attendance" ? `p${attPage}` : activeTab === "leave" ? `p${leavePage}` : "p1";
    return `${activeTab}::${JSON.stringify(appliedFilters)}::${pageToken}`;
  }, [activeTab, appliedFilters, attPage, leavePage]);

  const fetchTab = useCallback(
    async (tab: TabKey, filters: AnalyticsFilterState, key: string) => {
      if (sectionData[key]) {
        setLoadingTab(false);
        return;
      }
      setLoadingTab(true);
      setTabErrors((prev) => ({ ...prev, [tab]: "" }));
      try {
        const extra: Record<string, string | number> = {};
        if (tab === "attendance") extra.page = attPage;
        if (tab === "leave") extra.page = leavePage;
        const res = await api.get(`/company/analytics/${tab}/`, {
          params: buildFilterParams(filters, extra),
        });
        setSectionData((prev) => ({ ...prev, [key]: res.data }));
      } catch (err: any) {
        const msg = err.response?.data?.error?.message || `Failed to load ${tab} analytics.`;
        setTabErrors((prev) => ({ ...prev, [tab]: msg }));
      } finally {
        setLoadingTab(false);
      }
    },
    [attPage, leavePage, sectionData]
  );

  useEffect(() => {
    fetchTab(activeTab, appliedFilters, cacheKey);
  }, [activeTab, appliedFilters, cacheKey, fetchTab]);

  const handleApplyFilters = () => {
    setFilterError("");
    if (draftFilters.preset === "custom") {
      if (!draftFilters.start_date || !draftFilters.end_date) {
        setFilterError("Please select both Start Date and End Date for a custom range.");
        return;
      }
      if (draftFilters.start_date > draftFilters.end_date) {
        setFilterError("Start Date cannot be after End Date.");
        return;
      }
    }
    setAttPage(1);
    setLeavePage(1);
    setSectionData({});
    setAppliedFilters({ ...draftFilters });
  };

  const handleResetFilters = () => {
    setFilterError("");
    setAttPage(1);
    setLeavePage(1);
    setDraftFilters(INITIAL_FILTERS);
    setSectionData({});
    setAppliedFilters(INITIAL_FILTERS);
  };

  const handleExport = async (fmt: "csv" | "xlsx" | "pdf") => {
    setExporting(true);
    setFilterError("");
    try {
      await downloadAnalyticsExport(activeTab, fmt, appliedFilters);
    } catch (err: any) {
      setFilterError(err.response?.data?.error?.message || "Export failed. Check your access permissions.");
    } finally {
      setExporting(false);
    }
  };

  const currentPayload = sectionData[cacheKey];
  const respFilters = currentPayload?.filters;
  const periodLabel = respFilters
    ? `${respFilters.start_date} → ${respFilters.end_date}`
    : appliedFilters.preset.replace(/_/g, " ");

  const visibleTabs = useMemo(() => {
    return TAB_ITEMS.filter((t) => {
      if (t.key === "payroll" && meta && !meta.permissions?.can_view_payroll) return false;
      return true;
    });
  }, [meta]);

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
        <div>
          <h4 className="fw-bold mb-1 d-flex align-items-center gap-2">
            <BarChart3 size={22} className="text-primary" /> HR Analytics &amp; Business Intelligence
          </h4>
          <p className="text-muted small mb-0">
            Live multi-tenant PostgreSQL analytics scoped to your role permissions
            {meta?.scope ? ` (${meta.scope} view)` : ""}
          </p>
        </div>
      </div>

      <AnalyticsFilterBar
        draft={draftFilters}
        setDraft={setDraftFilters}
        departments={meta?.departments || []}
        branches={meta?.branches || []}
        employmentTypes={meta?.employment_types || []}
        activeCategory={activeTab}
        categories={visibleTabs.map((t) => ({ key: t.key, label: t.label }))}
        onCategoryChange={(cat) => setActiveTab(cat as TabKey)}
        onApply={handleApplyFilters}
        onReset={handleResetFilters}
        onExport={handleExport}
        exporting={exporting}
        activePeriodText={periodLabel}
        timezoneName={currentPayload?.metadata?.timezone || meta?.timezone}
        filterError={filterError}
      />

      {/* Section Navigation Tabs */}
      <ul className="nav nav-pills flex-wrap gap-2 mb-4">
        {visibleTabs.map((tab) => (
          <li className="nav-item" key={tab.key}>
            <button
              type="button"
              onClick={() => setActiveTab(tab.key)}
              className={`nav-link btn-sm d-inline-flex align-items-center gap-2 ${
                activeTab === tab.key ? "active fw-semibold" : "border bg-body text-body"
              }`}
            >
              {tab.icon}
              <span>{tab.label}</span>
            </button>
          </li>
        ))}
      </ul>

      {activeTab === "overview" && (
        <OverviewTab
          data={currentPayload?.data}
          loading={loadingTab && !currentPayload}
          error={tabErrors.overview}
          periodLabel={periodLabel}
        />
      )}
      {activeTab === "workforce" && (
        <WorkforceTab
          data={currentPayload?.data}
          loading={loadingTab && !currentPayload}
          error={tabErrors.workforce}
          periodLabel={periodLabel}
        />
      )}
      {activeTab === "attendance" && (
        <AttendanceTab
          data={currentPayload?.data}
          loading={loadingTab && !currentPayload}
          error={tabErrors.attendance}
          periodLabel={periodLabel}
          page={attPage}
          onPageChange={setAttPage}
        />
      )}
      {activeTab === "leave" && (
        <LeaveTab
          data={currentPayload?.data}
          loading={loadingTab && !currentPayload}
          error={tabErrors.leave}
          periodLabel={periodLabel}
          page={leavePage}
          onPageChange={setLeavePage}
        />
      )}
      {activeTab === "payroll" && (
        <PayrollTab
          data={currentPayload?.data}
          loading={loadingTab && !currentPayload}
          error={tabErrors.payroll}
          periodLabel={periodLabel}
        />
      )}
      {activeTab === "recruitment" && (
        <RecruitmentTab
          data={currentPayload?.data}
          loading={loadingTab && !currentPayload}
          error={tabErrors.recruitment}
          periodLabel={periodLabel}
        />
      )}
      {activeTab === "performance" && (
        <PerformanceTab
          data={currentPayload?.data}
          loading={loadingTab && !currentPayload}
          error={tabErrors.performance}
          periodLabel={periodLabel}
        />
      )}
    </div>
  );
};
