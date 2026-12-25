import React, { useEffect, useState } from "react";
import { CalendarDays, Pencil, Plus, Trash2, X } from "lucide-react";
import api from "../../services/api";
import { useAuth } from "../../contexts/AuthContext";

export const HolidaysPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const canManageHolidays = hasPermission("manage_company_settings") || hasPermission("manage_attendance");
  const [holidays, setHolidays] = useState<any[]>([]);
  const [branches, setBranches] = useState<any[]>([]);
  const [typeFilter, setTypeFilter] = useState<string>("");
  const [editingId, setEditingId] = useState<number | null>(null);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const emptyForm = {
    name: "",
    date: "",
    holiday_type: "Company",
    branch: "",
    is_optional: false,
  };
  const [form, setForm] = useState(emptyForm);

  const load = async () => {
    try {
      const hRes = await api.get("/company/time/holidays/");
      setHolidays(hRes.data.results || []);
      if (canManageHolidays) {
        const bRes = await api.get("/company/branches/");
        setBranches(bRes.data.results || []);
      }
    } catch {
      setErr("Failed to load holiday calendar.");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    const payload = {
      ...form,
      branch: form.branch ? Number(form.branch) : null,
    };
    try {
      if (editingId) {
        await api.patch(`/company/time/holidays/${editingId}/`, payload);
        setMsg("Holiday updated.");
      } else {
        await api.post("/company/time/holidays/", payload);
        setMsg("Holiday added to calendar.");
      }
      setEditingId(null);
      setForm(emptyForm);
      await load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to save holiday.");
    }
  };

  const startEdit = (h: any) => {
    setEditingId(h.id);
    setForm({
      name: h.name,
      date: h.date,
      holiday_type: h.holiday_type,
      branch: h.branch ? String(h.branch) : "",
      is_optional: Boolean(h.is_optional),
    });
  };

  const handleDelete = async (id: number) => {
    setMsg("");
    setErr("");
    try {
      await api.delete(`/company/time/holidays/${id}/`);
      setMsg("Holiday removed.");
      await load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to delete holiday.");
    }
  };

  const filtered = holidays.filter((h) => !typeFilter || h.holiday_type === typeFilter);

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">Holiday Calendar</h4>
          <p className="text-muted small mb-0">Manage national, regional, branch-specific, and optional company holidays</p>
        </div>
        <select
          className="form-select form-select-sm"
          style={{ width: 180 }}
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
        >
          <option value="">All Holiday Types</option>
          <option value="National">National</option>
          <option value="Regional">Regional</option>
          <option value="Company">Company</option>
        </select>
      </div>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      <div className="row g-4">
        {canManageHolidays && (
          <div className="col-lg-4">
            <form onSubmit={handleSubmit} className="r2s-card p-3">
            <div className="d-flex justify-content-between align-items-center mb-3">
              <h6 className="fw-bold mb-0">{editingId ? "Edit Holiday" : "Add Holiday"}</h6>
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
              <div className="col-12">
                <label className="form-label small mb-1">Holiday Name *</label>
                <input className="form-control form-control-sm" placeholder="e.g. Republic Day" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
              </div>
              <div className="col-6">
                <label className="form-label small mb-1">Date *</label>
                <input type="date" className="form-control form-control-sm" required value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} />
              </div>
              <div className="col-6">
                <label className="form-label small mb-1">Type</label>
                <select className="form-select form-select-sm" value={form.holiday_type} onChange={(e) => setForm({ ...form, holiday_type: e.target.value })}>
                  <option value="National">National</option>
                  <option value="Regional">Regional</option>
                  <option value="Company">Company</option>
                </select>
              </div>
              <div className="col-12">
                <label className="form-label small mb-1">Branch Applicability</label>
                <select className="form-select form-select-sm" value={form.branch} onChange={(e) => setForm({ ...form, branch: e.target.value })}>
                  <option value="">All Branches</option>
                  {branches.map((b) => (
                    <option key={b.id} value={b.id}>{b.name} ({b.code})</option>
                  ))}
                </select>
              </div>
              <div className="col-12 mt-2">
                <div className="form-check small">
                  <input type="checkbox" className="form-check-input" id="optHol" checked={form.is_optional} onChange={(e) => setForm({ ...form, is_optional: e.target.checked })} />
                  <label className="form-check-label" htmlFor="optHol">Optional / Restricted Holiday</label>
                </div>
              </div>
              <div className="col-12 mt-2">
                <button type="submit" className="btn btn-sm btn-primary w-100">
                  <Plus size={15} className="me-1" /> {editingId ? "Update Holiday" : "Add Holiday"}
                </button>
              </div>
            </div>
          </form>
        </div>
        )}

        <div className={canManageHolidays ? "col-lg-8" : "col-12"}>
          <div className="r2s-card p-3">
            <table className="table table-sm align-middle mb-0">
              <thead className="table-light">
                <tr>
                  <th>Date</th>
                  <th>Day</th>
                  <th>Holiday Name</th>
                  <th>Type</th>
                  <th>Branch</th>
                  {canManageHolidays && <th className="text-end">Actions</th>}
                </tr>
              </thead>
              <tbody>
                {filtered.map((h) => {
                  const dayLabel = h.date ? new Date(h.date + "T00:00:00").toLocaleDateString(undefined, { weekday: "short" }) : "";
                  return (
                    <tr key={h.id}>
                      <td className="small font-monospace">{h.date}</td>
                      <td className="small text-muted">{dayLabel}</td>
                      <td className="small fw-semibold">
                        <CalendarDays size={14} className="me-1 text-primary" />
                        {h.name}
                        {h.is_optional && <span className="badge bg-secondary-subtle text-secondary ms-1">Optional</span>}
                      </td>
                      <td className="small"><span className="badge bg-info-subtle text-info">{h.holiday_type}</span></td>
                      <td className="small text-muted">{h.branch_name || "All Branches"}</td>
                      {canManageHolidays && (
                        <td className="text-end">
                          <div className="btn-group btn-group-sm">
                            <button className="btn btn-outline-primary" onClick={() => startEdit(h)} title="Edit">
                              <Pencil size={13} />
                            </button>
                            <button className="btn btn-outline-danger" onClick={() => handleDelete(h.id)} title="Delete">
                              <Trash2 size={13} />
                            </button>
                          </div>
                        </td>
                      )}
                    </tr>
                  );
                })}
                {filtered.length === 0 && (
                  <tr><td colSpan={canManageHolidays ? 6 : 5} className="text-center py-4 text-muted small">No holidays added for this filter.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};
