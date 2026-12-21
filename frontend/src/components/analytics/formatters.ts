import api from "../../services/api";

export const CHART_COLORS = [
  "#2563EB",
  "#0D9488",
  "#4F46E5",
  "#059669",
  "#D97706",
  "#7C3AED",
  "#E11D48",
  "#0891B2",
];

export function formatINR(value: number | string | null | undefined, decimals = 0): string {
  const num = Number(value ?? 0);
  if (!Number.isFinite(num)) return "₹0";
  return `₹${num.toLocaleString("en-IN", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  })}`;
}

export function formatCompactINR(value: number): string {
  if (!Number.isFinite(value)) return "₹0";
  if (Math.abs(value) >= 10000000) return `₹${(value / 10000000).toFixed(1)}Cr`;
  if (Math.abs(value) >= 100000) return `₹${(value / 100000).toFixed(1)}L`;
  if (Math.abs(value) >= 1000) return `₹${(value / 1000).toFixed(0)}K`;
  return `₹${value}`;
}

export interface AnalyticsFilterState {
  preset: string;
  start_date: string;
  end_date: string;
  department: string;
  branch: string;
  employment_type: string;
}

export function buildFilterParams(f: AnalyticsFilterState, extra?: Record<string, string | number>) {
  const params: Record<string, string | number> = {
    preset: f.preset,
  };
  if (f.preset === "custom" && f.start_date && f.end_date) {
    params.start_date = f.start_date;
    params.end_date = f.end_date;
  }
  if (f.department) params.department = f.department;
  if (f.branch) params.branch = f.branch;
  if (f.employment_type) params.employment_type = f.employment_type;
  if (extra) Object.assign(params, extra);
  return params;
}

export async function downloadAnalyticsExport(
  section: string,
  format: "csv" | "xlsx" | "pdf",
  filters: AnalyticsFilterState
): Promise<void> {
  const params = buildFilterParams(filters, { section, file_format: format });
  const res = await api.get("/company/analytics/export/", { params, responseType: "blob" });
  const mime =
    format === "xlsx"
      ? "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
      : format === "pdf"
        ? "application/pdf"
        : "text/csv;charset=utf-8;";
  const blob = new Blob([res.data], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.setAttribute("download", `r2s_${section}_analytics.${format}`);
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}
