import React, { useEffect, useState } from "react";
import { CalendarDays, ChevronLeft, ChevronRight, Users } from "lucide-react";
import api from "../../services/api";

interface DayHeader {
  date: string;
  label: string;
}

interface RosterCell {
  date: string;
  day_name: string;
  shift_id: number | null;
  shift_code: string | null;
  shift_name: string | null;
  is_default: boolean;
  is_weekly_off: boolean;
}

interface RosterRow {
  employee_id: number;
  employee_code: string;
  full_name: string;
  department: string;
  designation: string;
  days: RosterCell[];
}

interface ShiftItem {
  id: number;
  name: string;
  code: string;
  start_time: string;
  end_time: string;
}

function getMondayISO(offsetWeeks = 0): string {
  const now = new Date();
  const day = now.getDay();
  const diffToMon = (day === 0 ? -6 : 1 - day) + offsetWeeks * 7;
  const target = new Date(now.getFullYear(), now.getMonth(), now.getDate() + diffToMon);
  return target.toISOString().slice(0, 10);
}

export const ShiftRosterPage: React.FC = () => {
  const [weekStart, setWeekStart] = useState<string>(() => getMondayISO(0));
  const [days, setDays] = useState<DayHeader[]>([]);
  const [shifts, setShifts] = useState<ShiftItem[]>([]);
  const [roster, setRoster] = useState<RosterRow[]>([]);
  const [search, setSearch] = useState("");
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [assignShiftId, setAssignShiftId] = useState<string>("");
  const [effFrom, setEffFrom] = useState<string>(() => getMondayISO(0));
  const [effTo, setEffTo] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const loadRoster = async (wk = weekStart) => {
    setLoading(true);
    try {
      const res = await api.get("/company/time/roster/", { params: { week_start: wk } });
      setDays(res.data.days || []);
      setShifts(res.data.shifts || []);
      setRoster(res.data.roster || []);
      if (!assignShiftId && res.data.shifts?.length) {
        setAssignShiftId(String(res.data.shifts[0].id));
      }
      setEffFrom(wk);
    } catch {
      setErr("Failed to load weekly shift roster.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRoster(weekStart);
  }, [weekStart]);

  const shiftWeek = (delta: number) => {
    const base = new Date(weekStart + "T00:00:00");
    base.setDate(base.getDate() + delta * 7);
    setWeekStart(base.toISOString().slice(0, 10));
  };

  const filtered = roster.filter(
    (r) =>
      r.full_name.toLowerCase().includes(search.toLowerCase()) ||
      r.employee_code.toLowerCase().includes(search.toLowerCase()) ||
      r.department.toLowerCase().includes(search.toLowerCase())
  );

  const toggleAll = () => {
    if (selectedIds.length === filtered.length) {
      setSelectedIds([]);
    } else {
      setSelectedIds(filtered.map((r) => r.employee_id));
    }
  };

  const toggleOne = (id: number) => {
    setSelectedIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const handleBulkAssign = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    if (selectedIds.length === 0) {
      setErr("Select at least one employee from the roster matrix.");
      return;
    }
    try {
      const res = await api.post("/company/time/roster/", {
        employee_ids: selectedIds,
        shift_id: Number(assignShiftId),
        effective_from: effFrom,
        effective_to: effTo || null,
      });
      setMsg(`Assigned shift to ${res.data.assigned_count} employee(s).`);
      setSelectedIds([]);
      await loadRoster(weekStart);
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Shift assignment failed.");
    }
  };

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">Weekly Shift Roster</h4>
          <p className="text-muted small mb-0">View weekly shift coverage and bulk-assign shifts across teams</p>
        </div>
        <div className="d-flex align-items-center gap-2">
          <button className="btn btn-sm btn-outline-secondary" onClick={() => shiftWeek(-1)}>
            <ChevronLeft size={16} /> Prev Week
          </button>
          <button className="btn btn-sm btn-outline-primary" onClick={() => setWeekStart(getMondayISO(0))}>
            <CalendarDays size={15} className="me-1" /> Current Week
          </button>
          <button className="btn btn-sm btn-outline-secondary" onClick={() => shiftWeek(1)}>
            Next Week <ChevronRight size={16} />
          </button>
        </div>
      </div>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      {/* Bulk Shift Assignment Bar */}
      <form onSubmit={handleBulkAssign} className="r2s-card p-3 mb-4">
        <div className="row g-2 align-items-end">
          <div className="col-md-3">
            <label className="form-label small fw-semibold mb-1">Target Shift</label>
            <select
              className="form-select form-select-sm"
              value={assignShiftId}
              onChange={(e) => setAssignShiftId(e.target.value)}
              required
            >
              <option value="">Select Shift</option>
              {shifts.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name} ({s.code}: {s.start_time.slice(0, 5)}–{s.end_time.slice(0, 5)})
                </option>
              ))}
            </select>
          </div>
          <div className="col-md-2">
            <label className="form-label small fw-semibold mb-1">Effective From</label>
            <input
              type="date"
              className="form-control form-control-sm"
              value={effFrom}
              onChange={(e) => setEffFrom(e.target.value)}
              required
            />
          </div>
          <div className="col-md-2">
            <label className="form-label small fw-semibold mb-1">Effective To (Opt.)</label>
            <input
              type="date"
              className="form-control form-control-sm"
              value={effTo}
              onChange={(e) => setEffTo(e.target.value)}
            />
          </div>
          <div className="col-md-3">
            <label className="form-label small fw-semibold mb-1">Search Employee</label>
            <input
              className="form-control form-control-sm"
              placeholder="Filter by name, code, dept..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <div className="col-md-2">
            <button type="submit" className="btn btn-sm btn-primary w-100">
              <Users size={15} className="me-1" /> Assign ({selectedIds.length})
            </button>
          </div>
        </div>
      </form>

      {/* Roster Matrix */}
      <div className="r2s-card p-3">
        {loading ? (
          <div className="text-center py-5">
            <div className="spinner-border text-primary" />
          </div>
        ) : (
          <div className="table-responsive">
            <table className="table table-sm align-middle mb-0">
              <thead className="table-light">
                <tr>
                  <th style={{ width: 32 }}>
                    <input
                      type="checkbox"
                      className="form-check-input"
                      checked={filtered.length > 0 && selectedIds.length === filtered.length}
                      onChange={toggleAll}
                    />
                  </th>
                  <th>Employee</th>
                  {days.map((d) => (
                    <th key={d.date} className="text-center small">
                      {d.label}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {filtered.map((row) => (
                  <tr key={row.employee_id}>
                    <td>
                      <input
                        type="checkbox"
                        className="form-check-input"
                        checked={selectedIds.includes(row.employee_id)}
                        onChange={() => toggleOne(row.employee_id)}
                      />
                    </td>
                    <td>
                      <div className="fw-semibold small">{row.full_name}</div>
                      <div className="text-muted" style={{ fontSize: "0.75rem" }}>
                        {row.employee_code} {row.department ? `· ${row.department}` : ""}
                      </div>
                    </td>
                    {row.days.map((c) => (
                      <td key={c.date} className="text-center">
                        {c.is_weekly_off ? (
                          <span className="badge bg-secondary-subtle text-secondary">W/O</span>
                        ) : c.shift_code ? (
                          <span
                            className={`badge ${
                              c.is_default ? "bg-info-subtle text-info" : "bg-primary-subtle text-primary"
                            }`}
                            title={`${c.shift_name}${c.is_default ? " (Default)" : ""}`}
                          >
                            {c.shift_code}
                          </span>
                        ) : (
                          <span className="text-muted small">—</span>
                        )}
                      </td>
                    ))}
                  </tr>
                ))}
                {filtered.length === 0 && (
                  <tr>
                    <td colSpan={9} className="text-center py-4 text-muted small">
                      No active employees found for this filter.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
