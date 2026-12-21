import React from "react";
import { Download, Filter, RotateCcw } from "lucide-react";
import { AnalyticsFilterState } from "./formatters";

const PRESETS = [
  { value: "today", label: "Today" },
  { value: "this_month", label: "This Month" },
  { value: "last_month", label: "Last Month" },
  { value: "last_3_months", label: "Last 3 Months" },
  { value: "last_6_months", label: "Last 6 Months" },
  { value: "this_year", label: "This Year" },
  { value: "custom", label: "Custom Date Range" },
];

export const AnalyticsFilterBar: React.FC<{
  draft: AnalyticsFilterState;
  setDraft: React.Dispatch<React.SetStateAction<AnalyticsFilterState>>;
  departments: Array<{ id: number; name: string }>;
  branches: Array<{ id: number; name: string }>;
  employmentTypes: string[];
  activeCategory: string;
  categories: Array<{ key: string; label: string }>;
  onCategoryChange: (cat: string) => void;
  onApply: () => void;
  onReset: () => void;
  onExport: (fmt: "csv" | "xlsx" | "pdf") => void;
  exporting?: boolean;
  activePeriodText?: string;
  timezoneName?: string;
  filterError?: string;
}> = ({
  draft,
  setDraft,
  departments,
  branches,
  employmentTypes,
  activeCategory,
  categories,
  onCategoryChange,
  onApply,
  onReset,
  onExport,
  exporting,
  activePeriodText,
  timezoneName,
  filterError,
}) => (
  <div className="r2s-card p-3 mb-4">
    <div className="row g-2 align-items-end">
      <div className="col-sm-6 col-lg-2">
        <label className="form-label small fw-medium mb-1">Date Range</label>
        <select
          className="form-select form-select-sm"
          value={draft.preset}
          onChange={(e) => setDraft({ ...draft, preset: e.target.value })}
        >
          {PRESETS.map((p) => (
            <option key={p.value} value={p.value}>{p.label}</option>
          ))}
        </select>
      </div>

      {draft.preset === "custom" && (
        <>
          <div className="col-sm-6 col-lg-2">
            <label className="form-label small fw-medium mb-1">Start Date</label>
            <input
              type="date"
              className="form-control form-control-sm"
              value={draft.start_date}
              onChange={(e) => setDraft({ ...draft, start_date: e.target.value })}
            />
          </div>
          <div className="col-sm-6 col-lg-2">
            <label className="form-label small fw-medium mb-1">End Date</label>
            <input
              type="date"
              className="form-control form-control-sm"
              value={draft.end_date}
              onChange={(e) => setDraft({ ...draft, end_date: e.target.value })}
            />
          </div>
        </>
      )}

      <div className="col-sm-6 col-lg-2">
        <label className="form-label small fw-medium mb-1">Department</label>
        <select
          className="form-select form-select-sm"
          value={draft.department}
          onChange={(e) => setDraft({ ...draft, department: e.target.value })}
        >
          <option value="">All Departments</option>
          {departments.map((d) => (
            <option key={d.id} value={d.id}>{d.name}</option>
          ))}
        </select>
      </div>

      <div className="col-sm-6 col-lg-2">
        <label className="form-label small fw-medium mb-1">Branch</label>
        <select
          className="form-select form-select-sm"
          value={draft.branch}
          onChange={(e) => setDraft({ ...draft, branch: e.target.value })}
        >
          <option value="">All Branches</option>
          {branches.map((b) => (
            <option key={b.id} value={b.id}>{b.name}</option>
          ))}
        </select>
      </div>

      <div className="col-sm-6 col-lg-2">
        <label className="form-label small fw-medium mb-1">Employment Type</label>
        <select
          className="form-select form-select-sm"
          value={draft.employment_type}
          onChange={(e) => setDraft({ ...draft, employment_type: e.target.value })}
        >
          <option value="">All Types</option>
          {employmentTypes.map((et) => (
            <option key={et} value={et}>{et}</option>
          ))}
        </select>
      </div>

      <div className="col-sm-6 col-lg-2">
        <label className="form-label small fw-medium mb-1">Report Category</label>
        <select
          className="form-select form-select-sm"
          value={activeCategory}
          onChange={(e) => onCategoryChange(e.target.value)}
        >
          {categories.map((c) => (
            <option key={c.key} value={c.key}>{c.label}</option>
          ))}
        </select>
      </div>

      <div className="col-12 d-flex flex-wrap justify-content-between align-items-center gap-2 pt-2 mt-1 border-top">
        <div className="d-flex flex-wrap align-items-center gap-2">
          <button type="button" onClick={onApply} className="btn btn-sm btn-primary d-inline-flex align-items-center gap-1">
            <Filter size={14} /> Apply Filters
          </button>
          <button type="button" onClick={onReset} className="btn btn-sm btn-outline-secondary d-inline-flex align-items-center gap-1">
            <RotateCcw size={14} /> Reset Filters
          </button>
          {activePeriodText && (
            <span className="badge text-bg-light border small fw-normal">
              Reporting Period: <strong>{activePeriodText}</strong>{timezoneName ? ` (${timezoneName})` : ""}
            </span>
          )}
        </div>

        <div className="btn-group btn-group-sm">
          <button type="button" disabled={exporting} onClick={() => onExport("csv")} className="btn btn-outline-primary d-inline-flex align-items-center gap-1">
            <Download size={13} /> CSV
          </button>
          <button type="button" disabled={exporting} onClick={() => onExport("xlsx")} className="btn btn-outline-primary">
            Excel (.xlsx)
          </button>
          <button type="button" disabled={exporting} onClick={() => onExport("pdf")} className="btn btn-outline-primary">
            PDF
          </button>
        </div>
      </div>

      {filterError && (
        <div className="col-12">
          <div className="alert alert-danger py-1 px-2 small mb-0">{filterError}</div>
        </div>
      )}
    </div>
  </div>
);
