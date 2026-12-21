import React from "react";
import { AlertCircle, ArrowDownRight, ArrowUpRight, Info, Minus } from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CHART_COLORS, formatCompactINR, formatINR } from "./formatters";

export interface KpiItem {
  key: string;
  title: string;
  value: number | null;
  formatted_value: string;
  previous_value: number | null;
  change_percent: number | null;
  positive_is_good: boolean;
  tooltip: string;
  available: boolean;
  restricted?: boolean;
}

export const KpiCard: React.FC<{ item: KpiItem; icon: React.ReactNode }> = ({ item, icon }) => {
  const delta = item.change_percent;
  const isUp = delta !== null && delta > 0;
  const isDown = delta !== null && delta < 0;
  const goodMove = (isUp && item.positive_is_good) || (isDown && !item.positive_is_good);
  const deltaColor =
    delta === null || delta === 0 ? "text-muted" : goodMove ? "text-success" : "text-danger";

  return (
    <div className="r2s-stat-card h-100 d-flex flex-column justify-content-between" title={item.tooltip}>
      <div className="d-flex justify-content-between align-items-start gap-2">
        <div>
          <div className="text-muted small fw-medium mb-1 d-flex align-items-center gap-1">
            <span>{item.title}</span>
            <Info size={12} className="text-muted opacity-75" />
          </div>
          <div className="fs-4 fw-bold">{item.formatted_value}</div>
        </div>
        <div className="p-2 rounded-3 bg-primary-subtle text-primary flex-shrink-0">{icon}</div>
      </div>

      <div className="d-flex align-items-center justify-content-between mt-2 pt-2 border-top small">
        <span className={`fw-semibold d-inline-flex align-items-center gap-1 ${deltaColor}`} style={{ fontSize: "0.75rem" }}>
          {delta === null ? (
            <>
              <Minus size={12} /> N/A vs prev
            </>
          ) : (
            <>
              {isUp ? <ArrowUpRight size={13} /> : isDown ? <ArrowDownRight size={13} /> : <Minus size={12} />}
              {delta > 0 ? `+${delta}%` : `${delta}%`} vs prev
            </>
          )}
        </span>
        {item.previous_value !== null && (
          <span className="text-muted" style={{ fontSize: "0.72rem" }}>
            Prev: {item.key === "monthly_gross_payroll" ? formatCompactINR(item.previous_value) : item.previous_value}
          </span>
        )}
      </div>
    </div>
  );
};

export const ChartCard: React.FC<{
  title: string;
  subtitle?: string;
  loading?: boolean;
  error?: string;
  empty?: boolean;
  emptyMessage?: string;
  unavailableReason?: string;
  rightSlot?: React.ReactNode;
  children: React.ReactNode;
}> = ({
  title,
  subtitle,
  loading,
  error,
  empty,
  emptyMessage = "No records match the selected reporting period and filters.",
  unavailableReason,
  rightSlot,
  children,
}) => (
  <div className="r2s-card p-3 h-100 d-flex flex-column">
    <div className="d-flex flex-wrap justify-content-between align-items-start gap-2 mb-3">
      <div>
        <h6 className="fw-bold mb-0">{title}</h6>
        {subtitle && <div className="text-muted" style={{ fontSize: "0.75rem" }}>{subtitle}</div>}
      </div>
      {rightSlot}
    </div>

    {loading ? (
      <div className="placeholder-glow py-5 flex-grow-1 d-flex flex-column justify-content-center gap-2">
        <span className="placeholder col-12 rounded" style={{ height: 22 }} />
        <span className="placeholder col-10 rounded" style={{ height: 22 }} />
        <span className="placeholder col-8 rounded" style={{ height: 22 }} />
      </div>
    ) : error ? (
      <div className="alert alert-danger small py-2 mb-0 d-flex align-items-center gap-2">
        <AlertCircle size={15} /> {error}
      </div>
    ) : unavailableReason ? (
      <div className="border rounded-3 p-4 text-center text-muted small my-auto">
        <div className="fw-semibold mb-1">Data Not Available / Module Not Configured</div>
        <div>{unavailableReason}</div>
      </div>
    ) : empty ? (
      <div className="border rounded-3 p-4 text-center text-muted small my-auto">{emptyMessage}</div>
    ) : (
      <div className="flex-grow-1">{children}</div>
    )}
  </div>
);

export const AnalyticsBarChart: React.FC<{
  data: any[];
  xKey: string;
  bars: Array<{ key: string; name: string; color?: string }>;
  horizontal?: boolean;
  isCurrency?: boolean;
  isPercent?: boolean;
  height?: number;
  onBarClick?: (payload: any) => void;
}> = ({ data, xKey, bars, horizontal = false, isCurrency = false, isPercent = false, height = 250, onBarClick }) => (
  <ResponsiveContainer width="100%" height={height}>
    <BarChart data={data} layout={horizontal ? "vertical" : "horizontal"} margin={{ top: 8, right: 16, left: 4, bottom: 4 }}>
      <CartesianGrid strokeDasharray="3 3" stroke="rgba(148, 163, 184, 0.25)" />
      {horizontal ? (
        <>
          <XAxis type="number" allowDecimals={isPercent} tickFormatter={isCurrency ? formatCompactINR : isPercent ? (v) => `${v}%` : undefined} tick={{ fontSize: 11 }} />
          <YAxis type="category" dataKey={xKey} width={115} tick={{ fontSize: 11 }} />
        </>
      ) : (
        <>
          <XAxis dataKey={xKey} tick={{ fontSize: 11 }} />
          <YAxis allowDecimals={isPercent} tickFormatter={isCurrency ? formatCompactINR : isPercent ? (v) => `${v}%` : undefined} tick={{ fontSize: 11 }} />
        </>
      )}
      <Tooltip
        formatter={(val: any, name: string) =>
          isCurrency ? [formatINR(val, 2), name] : isPercent ? [`${val}%`, name] : [val, name]
        }
      />
      {bars.length > 1 && <Legend wrapperStyle={{ fontSize: "12px" }} />}
      {bars.map((b, i) => (
        <Bar
          key={b.key}
          dataKey={b.key}
          name={b.name}
          fill={b.color || CHART_COLORS[i % CHART_COLORS.length]}
          radius={horizontal ? [0, 6, 6, 0] : [6, 6, 0, 0]}
          style={onBarClick ? { cursor: "pointer" } : undefined}
          onClick={onBarClick ? (entry: any) => onBarClick(entry) : undefined}
        />
      ))}
    </BarChart>
  </ResponsiveContainer>
);

export const AnalyticsLineChart: React.FC<{
  data: any[];
  xKey: string;
  lines: Array<{ key: string; name: string; color?: string }>;
  isCurrency?: boolean;
  isPercent?: boolean;
  height?: number;
}> = ({ data, xKey, lines, isCurrency = false, isPercent = false, height = 250 }) => (
  <ResponsiveContainer width="100%" height={height}>
    <LineChart data={data} margin={{ top: 8, right: 16, left: 4, bottom: 4 }}>
      <CartesianGrid strokeDasharray="3 3" stroke="rgba(148, 163, 184, 0.25)" />
      <XAxis dataKey={xKey} tick={{ fontSize: 11 }} />
      <YAxis allowDecimals={isPercent} tickFormatter={isCurrency ? formatCompactINR : isPercent ? (v) => `${v}%` : undefined} tick={{ fontSize: 11 }} />
      <Tooltip
        formatter={(val: any, name: string) =>
          isCurrency ? [formatINR(val, 2), name] : isPercent ? [`${val}%`, name] : [val, name]
        }
      />
      <Legend wrapperStyle={{ fontSize: "12px" }} />
      {lines.map((l, i) => (
        <Line
          key={l.key}
          type="monotone"
          dataKey={l.key}
          name={l.name}
          stroke={l.color || CHART_COLORS[i % CHART_COLORS.length]}
          strokeWidth={2.5}
          dot={{ r: 3 }}
        />
      ))}
    </LineChart>
  </ResponsiveContainer>
);

export const AnalyticsAreaChart: React.FC<{
  data: any[];
  xKey: string;
  areas: Array<{ key: string; name: string; color?: string }>;
  isCurrency?: boolean;
  height?: number;
}> = ({ data, xKey, areas, isCurrency = false, height = 250 }) => (
  <ResponsiveContainer width="100%" height={height}>
    <AreaChart data={data} margin={{ top: 8, right: 16, left: 4, bottom: 4 }}>
      <CartesianGrid strokeDasharray="3 3" stroke="rgba(148, 163, 184, 0.25)" />
      <XAxis dataKey={xKey} tick={{ fontSize: 11 }} />
      <YAxis tickFormatter={isCurrency ? formatCompactINR : undefined} tick={{ fontSize: 11 }} />
      <Tooltip formatter={(val: any, name: string) => [isCurrency ? formatINR(val, 2) : val, name]} />
      <Legend wrapperStyle={{ fontSize: "12px" }} />
      {areas.map((a, i) => {
        const clr = a.color || CHART_COLORS[i % CHART_COLORS.length];
        return (
          <Area key={a.key} type="monotone" dataKey={a.key} name={a.name} stroke={clr} fill={clr} fillOpacity={0.18} strokeWidth={2} />
        );
      })}
    </AreaChart>
  </ResponsiveContainer>
);

export const AnalyticsPieChart: React.FC<{
  data: any[];
  nameKey: string;
  valueKey: string;
  donut?: boolean;
  isCurrency?: boolean;
  height?: number;
}> = ({ data, nameKey, valueKey, donut = false, isCurrency = false, height = 250 }) => (
  <ResponsiveContainer width="100%" height={height}>
    <PieChart>
      <Pie
        data={data}
        dataKey={valueKey}
        nameKey={nameKey}
        cx="50%"
        cy="50%"
        innerRadius={donut ? 56 : 0}
        outerRadius={88}
        paddingAngle={donut ? 3 : 1}
      >
        {data.map((_, idx) => (
          <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
        ))}
      </Pie>
      <Tooltip formatter={(val: any, name: string) => [isCurrency ? formatINR(val, 2) : val, name]} />
      <Legend wrapperStyle={{ fontSize: "12px" }} />
    </PieChart>
  </ResponsiveContainer>
);

export const AnalyticsStackedBarChart: React.FC<{
  data: any[];
  xKey: string;
  bars: Array<{ key: string; name: string; color?: string }>;
  isCurrency?: boolean;
  height?: number;
}> = ({ data, xKey, bars, isCurrency = false, height = 260 }) => (
  <ResponsiveContainer width="100%" height={height}>
    <BarChart data={data} margin={{ top: 8, right: 16, left: 4, bottom: 4 }}>
      <CartesianGrid strokeDasharray="3 3" stroke="rgba(148, 163, 184, 0.25)" />
      <XAxis dataKey={xKey} tick={{ fontSize: 11 }} />
      <YAxis tickFormatter={isCurrency ? formatCompactINR : undefined} tick={{ fontSize: 11 }} />
      <Tooltip formatter={(val: any, name: string) => [isCurrency ? formatINR(val, 2) : val, name]} />
      <Legend wrapperStyle={{ fontSize: "12px" }} />
      {bars.map((b, i) => (
        <Bar key={b.key} dataKey={b.key} name={b.name} stackId="a" fill={b.color || CHART_COLORS[i % CHART_COLORS.length]} />
      ))}
    </BarChart>
  </ResponsiveContainer>
);

export const PaginatedAnalyticsTable: React.FC<{
  columns: Array<{ key: string; label: string; align?: "start" | "end" }>;
  rows: any[];
  page: number;
  totalPages: number;
  totalCount: number;
  onPageChange: (nextPage: number) => void;
  emptyText?: string;
}> = ({ columns, rows, page, totalPages, totalCount, onPageChange, emptyText = "No records found." }) => (
  <div>
    <div className="table-responsive">
      <table className="table table-sm table-hover align-middle mb-0">
        <thead className="table-light">
          <tr>
            {columns.map((c) => (
              <th key={c.key} className={`small ${c.align === "end" ? "text-end" : ""}`}>
                {c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, idx) => (
            <tr key={idx}>
              {columns.map((c) => (
                <td key={c.key} className={`small ${c.align === "end" ? "text-end" : ""}`}>
                  {r[c.key] ?? "—"}
                </td>
              ))}
            </tr>
          ))}
          {rows.length === 0 && (
            <tr>
              <td colSpan={columns.length} className="text-center text-muted small py-4">
                {emptyText}
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
    <div className="d-flex justify-content-between align-items-center mt-2 pt-2 border-top small text-muted">
      <span>Total: {totalCount} records</span>
      <div className="btn-group btn-group-sm">
        <button type="button" className="btn btn-outline-secondary" disabled={page <= 1} onClick={() => onPageChange(page - 1)}>
          Previous
        </button>
        <span className="btn btn-outline-secondary disabled">
          Page {page} / {totalPages}
        </span>
        <button type="button" className="btn btn-outline-secondary" disabled={page >= totalPages} onClick={() => onPageChange(page + 1)}>
          Next
        </button>
      </div>
    </div>
  </div>
);
