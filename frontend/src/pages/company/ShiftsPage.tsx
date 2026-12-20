import React, { useEffect, useState } from "react";
import { Pencil, Plus, Trash2, X } from "lucide-react";
import api from "../../services/api";

const WEEK_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

export const ShiftsPage: React.FC = () => {
  const [shifts, setShifts] = useState<any[]>([]);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const emptyForm = {
    name: "",
    code: "",
    start_time: "09:30",
    end_time: "18:30",
    grace_minutes: 15,
    half_day_hours: "4.00",
    full_day_hours: "8.00",
    weekly_off_days: ["Saturday", "Sunday"] as string[],
    is_default: false,
  };
  const [form, setForm] = useState(emptyForm);

  const load = async () => {
    try {
      const res = await api.get("/company/time/shifts/");
      setShifts(res.data.results || []);
    } catch {
      setErr("Failed to load shifts.");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const toggleDay = (day: string) => {
    setForm((prev) => ({
      ...prev,
      weekly_off_days: prev.weekly_off_days.includes(day)
        ? prev.weekly_off_days.filter((d) => d !== day)
        : [...prev.weekly_off_days, day],
    }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      if (editingId) {
        await api.patch(`/company/time/shifts/${editingId}/`, form);
        setMsg("Shift updated.");
      } else {
        await api.post("/company/time/shifts/", form);
        setMsg("Shift created.");
      }
      setEditingId(null);
      setForm(emptyForm);
      await load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to save shift.");
    }
  };

  const startEdit = (s: any) => {
    setEditingId(s.id);
    setForm({
      name: s.name,
      code: s.code,
      start_time: (s.start_time || "09:30").slice(0, 5),
      end_time: (s.end_time || "18:30").slice(0, 5),
      grace_minutes: s.grace_minutes ?? 15,
      half_day_hours: String(s.half_day_hours || "4.00"),
      full_day_hours: String(s.full_day_hours || "8.00"),
      weekly_off_days: s.weekly_off_days || ["Saturday", "Sunday"],
      is_default: Boolean(s.is_default),
    });
  };

  const handleDelete = async (id: number) => {
    setMsg("");
    setErr("");
    try {
      await api.delete(`/company/time/shifts/${id}/`);
      setMsg("Shift deleted.");
      await load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Cannot delete shift with downstream links.");
    }
  };

  return (
    <div>
      <div className="mb-4">
        <h4 className="fw-bold mb-1">Work Shifts</h4>
        <p className="text-muted small mb-0">Configure shift timings, grace periods, full/half-day thresholds, and weekly offs</p>
      </div>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      <div className="row g-4">
        <div className="col-lg-4">
          <form onSubmit={handleSubmit} className="r2s-card p-3">
            <div className="d-flex justify-content-between align-items-center mb-3">
              <h6 className="fw-bold mb-0">{editingId ? "Edit Shift" : "Add Work Shift"}</h6>
              {editingId && (
                <button
                  type="button"
                  className="btn btn-sm btn-outline-secondary"
                  onClick={() => {
                    setEditingId(null);
                    setForm(emptyForm);
                  }}
                >
                  <X size={14} />
                </button>
              )}
            </div>
            <div className="row g-2">
              <div className="col-8">
                <label className="form-label small mb-1">Shift Name *</label>
                <input className="form-control form-control-sm" placeholder="e.g. General Shift" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
              </div>
              <div className="col-4">
                <label className="form-label small mb-1">Code *</label>
                <input className="form-control form-control-sm" placeholder="GEN" required value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value.toUpperCase() })} />
              </div>
              <div className="col-4">
                <label className="form-label small mb-1">Start Time</label>
                <input type="time" className="form-control form-control-sm" value={form.start_time} onChange={(e) => setForm({ ...form, start_time: e.target.value })} />
              </div>
              <div className="col-4">
                <label className="form-label small mb-1">End Time</label>
                <input type="time" className="form-control form-control-sm" value={form.end_time} onChange={(e) => setForm({ ...form, end_time: e.target.value })} />
              </div>
              <div className="col-4">
                <label className="form-label small mb-1">Grace (min)</label>
                <input type="number" min={0} className="form-control form-control-sm" value={form.grace_minutes} onChange={(e) => setForm({ ...form, grace_minutes: Number(e.target.value) })} />
              </div>
              <div className="col-6">
                <label className="form-label small mb-1">Half-Day Hours</label>
                <input type="number" step="0.5" className="form-control form-control-sm" value={form.half_day_hours} onChange={(e) => setForm({ ...form, half_day_hours: e.target.value })} />
              </div>
              <div className="col-6">
                <label className="form-label small mb-1">Full-Day Hours</label>
                <input type="number" step="0.5" className="form-control form-control-sm" value={form.full_day_hours} onChange={(e) => setForm({ ...form, full_day_hours: e.target.value })} />
              </div>
              <div className="col-12 mt-2">
                <label className="form-label small mb-1">Weekly Off Days</label>
                <div className="d-flex flex-wrap gap-2">
                  {WEEK_DAYS.map((day) => (
                    <label key={day} className="form-check-label small d-flex align-items-center gap-1 border rounded px-2 py-1">
                      <input
                        type="checkbox"
                        className="form-check-input mt-0"
                        checked={form.weekly_off_days.includes(day)}
                        onChange={() => toggleDay(day)}
                      />
                      {day.slice(0, 3)}
                    </label>
                  ))}
                </div>
              </div>
              <div className="col-12 mt-2">
                <div className="form-check small">
                  <input type="checkbox" className="form-check-input" id="defShift" checked={form.is_default} onChange={(e) => setForm({ ...form, is_default: e.target.checked })} />
                  <label className="form-check-label" htmlFor="defShift">Set as Default Company Shift</label>
                </div>
              </div>
              <div className="col-12 mt-2">
                <button type="submit" className="btn btn-sm btn-primary w-100">
                  <Plus size={15} className="me-1" /> {editingId ? "Update Shift" : "Create Shift"}
                </button>
              </div>
            </div>
          </form>
        </div>

        <div className="col-lg-8">
          <div className="r2s-card p-3">
            <table className="table table-sm align-middle mb-0">
              <thead className="table-light">
                <tr>
                  <th>Code</th>
                  <th>Shift</th>
                  <th>Timing</th>
                  <th>Grace / Hours</th>
                  <th>Weekly Offs</th>
                  <th className="text-end">Actions</th>
                </tr>
              </thead>
              <tbody>
                {shifts.map((s) => (
                  <tr key={s.id}>
                    <td className="small fw-semibold font-monospace">{s.code}</td>
                    <td className="small">
                      <span className="fw-semibold">{s.name}</span>{" "}
                      {s.is_default && <span className="badge bg-primary-subtle text-primary">Default</span>}
                    </td>
                    <td className="small">{(s.start_time || "").slice(0, 5)} – {(s.end_time || "").slice(0, 5)}</td>
                    <td className="small">{s.grace_minutes}m · {s.full_day_hours}h</td>
                    <td className="small text-muted">{(s.weekly_off_days || []).map((d: string) => d.slice(0, 3)).join(", ") || "None"}</td>
                    <td className="text-end">
                      <div className="btn-group btn-group-sm">
                        <button className="btn btn-outline-primary" onClick={() => startEdit(s)} title="Edit">
                          <Pencil size={13} />
                        </button>
                        <button className="btn btn-outline-danger" onClick={() => handleDelete(s.id)} title="Delete">
                          <Trash2 size={13} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
                {shifts.length === 0 && (
                  <tr><td colSpan={6} className="text-center py-4 text-muted small">No work shifts configured yet.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};
