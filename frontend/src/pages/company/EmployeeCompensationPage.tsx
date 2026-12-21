import React, { useEffect, useState } from "react";
import { Pencil, Plus, Trash2, Wand2 } from "lucide-react";
import api from "../../services/api";
import { splitAnnualCtcMonthly } from "../../utils/compensation";

export const EmployeeCompensationPage: React.FC = () => {
  const [tab, setTab] = useState<"employee" | "roles">("employee");
  const [comps, setComps] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [roleTemplates, setRoleTemplates] = useState<any[]>([]);
  const [designations, setDesignations] = useState<any[]>([]);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const [form, setForm] = useState({
    employee: "",
    ctc_annual: "1200000.00",
    basic_monthly: "50000.00",
    hra_monthly: "25000.00",
    special_allowance_monthly: "25000.00",
    other_allowances_monthly: "0.00",
    tax_regime: "New",
    work_state: "Maharashtra",
    effective_from: new Date().toISOString().slice(0, 10),
    pf_applicable: true,
    esi_applicable: false,
    pt_applicable: true,
    lwf_applicable: true,
  });

  const EMPTY_ROLE_FORM = {
    designation: "",
    ctc_annual: "1200000.00",
    basic_monthly: "50000.00",
    hra_monthly: "20000.00",
    conveyance_monthly: "1600.00",
    special_allowance_monthly: "28400.00",
    other_allowances_monthly: "0.00",
    variable_pay_annual: "0.00",
    joining_bonus: "0.00",
    tax_regime: "New",
    work_state: "Maharashtra",
    pf_applicable: true,
    esi_applicable: false,
    pt_applicable: true,
    lwf_applicable: true,
    notes: "",
  };
  const [roleForm, setRoleForm] = useState({ ...EMPTY_ROLE_FORM });
  const [editingRoleId, setEditingRoleId] = useState<number | null>(null);

  const load = () => {
    api.get("/company/payroll/compensations/").then((res) => setComps(res.data.results || []));
    api.get("/company/hr/employees/").then((res) => {
      const list = res.data.results || [];
      setEmployees(list);
      if (list.length && !form.employee) setForm((f) => ({ ...f, employee: String(list[0].id) }));
    });
    api.get("/company/payroll/role-compensations/").then((res) => setRoleTemplates(res.data.results || []));
    api.get("/company/hr/designations/").then((res) => {
      const list = res.data.results || [];
      setDesignations(list);
      if (list.length && !roleForm.designation) setRoleForm((r) => ({ ...r, designation: String(list[0].id) }));
    });
  };

  useEffect(() => {
    load();
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      await api.post("/company/payroll/compensations/", { ...form, employee: Number(form.employee) });
      setMsg("Employee compensation structure assigned.");
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to save employee compensation.");
    }
  };

  const handleSaveRoleTemplate = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      const payload = {
        ...roleForm,
        designation: Number(roleForm.designation),
      };
      if (editingRoleId) {
        await api.patch(`/company/payroll/role-compensations/${editingRoleId}/`, payload);
        setMsg("Role compensation template updated.");
      } else {
        await api.post("/company/payroll/role-compensations/", payload);
        setMsg("Role-wise compensation template saved.");
      }
      setEditingRoleId(null);
      setRoleForm({ ...EMPTY_ROLE_FORM, designation: designations[0]?.id ? String(designations[0].id) : "" });
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to save role compensation template.");
    }
  };

  const editRoleTpl = (t: any) => {
    setEditingRoleId(t.id);
    setRoleForm({
      designation: String(t.designation),
      ctc_annual: String(t.ctc_annual),
      basic_monthly: String(t.basic_monthly),
      hra_monthly: String(t.hra_monthly),
      conveyance_monthly: String(t.conveyance_monthly || "0.00"),
      special_allowance_monthly: String(t.special_allowance_monthly),
      other_allowances_monthly: String(t.other_allowances_monthly || "0.00"),
      variable_pay_annual: String(t.variable_pay_annual || "0.00"),
      joining_bonus: String(t.joining_bonus || "0.00"),
      tax_regime: t.tax_regime || "New",
      work_state: t.work_state || "Maharashtra",
      pf_applicable: Boolean(t.pf_applicable),
      esi_applicable: Boolean(t.esi_applicable),
      pt_applicable: Boolean(t.pt_applicable),
      lwf_applicable: Boolean(t.lwf_applicable),
      notes: t.notes || "",
    });
  };

  const deleteRoleTpl = async (t: any) => {
    if (!window.confirm(`Delete compensation template for ${t.designation_title}?`)) return;
    setMsg("");
    setErr("");
    try {
      await api.delete(`/company/payroll/role-compensations/${t.id}/`);
      setMsg("Role compensation template deleted.");
      load();
    } catch {
      setErr("Failed to delete role compensation template.");
    }
  };

  return (
    <div>
      <h4 className="fw-bold mb-1">Employee &amp; Role Compensation Setup</h4>
      <p className="text-muted small mb-3">
        Configure employee CTC structures and standardized role-wise compensation templates for recruitment offers
      </p>

      <ul className="nav nav-tabs mb-4">
        <li className="nav-item">
          <button type="button" className={`nav-link ${tab === "employee" ? "active" : ""}`} onClick={() => setTab("employee")}>
            Employee Compensation ({comps.length})
          </button>
        </li>
        <li className="nav-item">
          <button type="button" className={`nav-link ${tab === "roles" ? "active" : ""}`} onClick={() => setTab("roles")}>
            Role-Wise Compensation Templates ({roleTemplates.length})
          </button>
        </li>
      </ul>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      {tab === "employee" ? (
        <>
          <form onSubmit={handleSave} className="r2s-card p-4 mb-4">
            <div className="row g-3">
              <div className="col-md-4">
                <label className="form-label small fw-medium">Employee *</label>
                <select className="form-select form-select-sm" required value={form.employee} onChange={(e) => setForm({ ...form, employee: e.target.value })}>
                  {employees.map((e) => <option key={e.id} value={e.id}>{e.full_name} ({e.employee_code})</option>)}
                </select>
              </div>
              <div className="col-md-2">
                <label className="form-label small fw-medium">Annual CTC (₹)</label>
                <input type="number" step="0.01" className="form-control form-control-sm" value={form.ctc_annual} onChange={(e) => setForm({ ...form, ctc_annual: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small fw-medium">Basic / mo</label>
                <input type="number" step="0.01" className="form-control form-control-sm" value={form.basic_monthly} onChange={(e) => setForm({ ...form, basic_monthly: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small fw-medium">HRA / mo</label>
                <input type="number" step="0.01" className="form-control form-control-sm" value={form.hra_monthly} onChange={(e) => setForm({ ...form, hra_monthly: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small fw-medium">Special Allow / mo</label>
                <input type="number" step="0.01" className="form-control form-control-sm" value={form.special_allowance_monthly} onChange={(e) => setForm({ ...form, special_allowance_monthly: e.target.value })} />
              </div>
              <div className="col-md-3">
                <label className="form-label small fw-medium">Work State (PT/LWF)</label>
                <select className="form-select form-select-sm" value={form.work_state} onChange={(e) => setForm({ ...form, work_state: e.target.value })}>
                  <option value="Maharashtra">Maharashtra</option>
                  <option value="Karnataka">Karnataka</option>
                  <option value="Tamil Nadu">Tamil Nadu</option>
                  <option value="Delhi">Delhi</option>
                </select>
              </div>
              <div className="col-md-3">
                <label className="form-label small fw-medium">Tax Regime</label>
                <select className="form-select form-select-sm" value={form.tax_regime} onChange={(e) => setForm({ ...form, tax_regime: e.target.value })}>
                  <option value="New">New Regime</option>
                  <option value="Old">Old Regime</option>
                </select>
              </div>
              <div className="col-md-3">
                <label className="form-label small fw-medium">Effective From</label>
                <input type="date" className="form-control form-control-sm" value={form.effective_from} onChange={(e) => setForm({ ...form, effective_from: e.target.value })} />
              </div>
              <div className="col-md-3 d-flex align-items-end gap-3 pb-1">
                <label className="small"><input type="checkbox" className="form-check-input me-1" checked={form.pf_applicable} onChange={(e) => setForm({ ...form, pf_applicable: e.target.checked })} />PF</label>
                <label className="small"><input type="checkbox" className="form-check-input me-1" checked={form.esi_applicable} onChange={(e) => setForm({ ...form, esi_applicable: e.target.checked })} />ESI</label>
                <label className="small"><input type="checkbox" className="form-check-input me-1" checked={form.pt_applicable} onChange={(e) => setForm({ ...form, pt_applicable: e.target.checked })} />PT</label>
              </div>
            </div>
            <button type="submit" disabled={!employees.length} className="btn btn-sm btn-primary mt-3">Save Compensation</button>
          </form>

          <div className="r2s-card overflow-hidden">
            <table className="table table-sm table-hover align-middle mb-0">
              <thead className="table-light">
                <tr><th>Employee</th><th>Annual CTC</th><th>Monthly Gross</th><th>Basic</th><th>State</th><th>Regime</th></tr>
              </thead>
              <tbody>
                {comps.map((c) => (
                  <tr key={c.id}>
                    <td className="small fw-medium">{c.employee_name} ({c.employee_code})</td>
                    <td className="small">₹{c.ctc_annual}</td>
                    <td className="small fw-semibold">₹{c.monthly_gross_fixed}</td>
                    <td className="small">₹{c.basic_monthly}</td>
                    <td className="small">{c.work_state}</td>
                    <td className="small">{c.tax_regime}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      ) : (
        <>
          <form onSubmit={handleSaveRoleTemplate} className="r2s-card p-4 mb-4">
            <div className="d-flex justify-content-between align-items-center mb-3">
              <h6 className="fw-bold mb-0">{editingRoleId ? "Edit Role Compensation Template" : "Create Role Compensation Template"}</h6>
              <button
                type="button"
                className="btn btn-sm btn-outline-secondary d-inline-flex align-items-center gap-1"
                onClick={() => setRoleForm({ ...roleForm, ...splitAnnualCtcMonthly(roleForm.ctc_annual) })}
              >
                <Wand2 size={14} /> Auto-Split CTC
              </button>
            </div>
            <div className="row g-3">
              <div className="col-md-4">
                <label className="form-label small fw-medium">Job Role / Designation *</label>
                <select
                  className="form-select form-select-sm"
                  required
                  disabled={editingRoleId !== null}
                  value={roleForm.designation}
                  onChange={(e) => setRoleForm({ ...roleForm, designation: e.target.value })}
                >
                  <option value="">-- Select Designation --</option>
                  {designations.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.code} · {d.title}{d.level ? ` (${d.level})` : ""}
                    </option>
                  ))}
                </select>
              </div>
              <div className="col-md-2">
                <label className="form-label small fw-medium">Annual CTC (₹) *</label>
                <input type="number" step="0.01" required className="form-control form-control-sm" value={roleForm.ctc_annual} onChange={(e) => setRoleForm({ ...roleForm, ctc_annual: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small fw-medium">Basic / mo *</label>
                <input type="number" step="0.01" required className="form-control form-control-sm" value={roleForm.basic_monthly} onChange={(e) => setRoleForm({ ...roleForm, basic_monthly: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small fw-medium">HRA / mo</label>
                <input type="number" step="0.01" className="form-control form-control-sm" value={roleForm.hra_monthly} onChange={(e) => setRoleForm({ ...roleForm, hra_monthly: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small fw-medium">Conveyance / mo</label>
                <input type="number" step="0.01" className="form-control form-control-sm" value={roleForm.conveyance_monthly} onChange={(e) => setRoleForm({ ...roleForm, conveyance_monthly: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small fw-medium">Special Allow / mo</label>
                <input type="number" step="0.01" className="form-control form-control-sm" value={roleForm.special_allowance_monthly} onChange={(e) => setRoleForm({ ...roleForm, special_allowance_monthly: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small fw-medium">Other Allow / mo</label>
                <input type="number" step="0.01" className="form-control form-control-sm" value={roleForm.other_allowances_monthly} onChange={(e) => setRoleForm({ ...roleForm, other_allowances_monthly: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small fw-medium">Variable Pay / yr</label>
                <input type="number" step="0.01" className="form-control form-control-sm" value={roleForm.variable_pay_annual} onChange={(e) => setRoleForm({ ...roleForm, variable_pay_annual: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small fw-medium">Joining Bonus</label>
                <input type="number" step="0.01" className="form-control form-control-sm" value={roleForm.joining_bonus} onChange={(e) => setRoleForm({ ...roleForm, joining_bonus: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small fw-medium">Default State</label>
                <select className="form-select form-select-sm" value={roleForm.work_state} onChange={(e) => setRoleForm({ ...roleForm, work_state: e.target.value })}>
                  <option value="Maharashtra">Maharashtra</option>
                  <option value="Karnataka">Karnataka</option>
                  <option value="Tamil Nadu">Tamil Nadu</option>
                  <option value="Delhi">Delhi</option>
                </select>
              </div>
              <div className="col-md-2">
                <label className="form-label small fw-medium">Tax Regime</label>
                <select className="form-select form-select-sm" value={roleForm.tax_regime} onChange={(e) => setRoleForm({ ...roleForm, tax_regime: e.target.value })}>
                  <option value="New">New Regime</option>
                  <option value="Old">Old Regime</option>
                </select>
              </div>
              <div className="col-md-4 d-flex align-items-end gap-3 pb-1">
                <label className="small"><input type="checkbox" className="form-check-input me-1" checked={roleForm.pf_applicable} onChange={(e) => setRoleForm({ ...roleForm, pf_applicable: e.target.checked })} />PF</label>
                <label className="small"><input type="checkbox" className="form-check-input me-1" checked={roleForm.esi_applicable} onChange={(e) => setRoleForm({ ...roleForm, esi_applicable: e.target.checked })} />ESI</label>
                <label className="small"><input type="checkbox" className="form-check-input me-1" checked={roleForm.pt_applicable} onChange={(e) => setRoleForm({ ...roleForm, pt_applicable: e.target.checked })} />PT</label>
                <label className="small"><input type="checkbox" className="form-check-input me-1" checked={roleForm.lwf_applicable} onChange={(e) => setRoleForm({ ...roleForm, lwf_applicable: e.target.checked })} />LWF</label>
              </div>
              <div className="col-md-8">
                <label className="form-label small fw-medium">Band Notes</label>
                <input className="form-control form-control-sm" placeholder="e.g., Standard L4 compensation band (can be revised during offer)" value={roleForm.notes} onChange={(e) => setRoleForm({ ...roleForm, notes: e.target.value })} />
              </div>
            </div>
            <div className="mt-3 d-flex gap-2">
              <button type="submit" disabled={!designations.length} className="btn btn-sm btn-primary d-inline-flex align-items-center gap-1">
                <Plus size={14} /> {editingRoleId ? "Update Role Template" : "Save Role Template"}
              </button>
              {editingRoleId && (
                <button
                  type="button"
                  className="btn btn-sm btn-outline-secondary"
                  onClick={() => {
                    setEditingRoleId(null);
                    setRoleForm({ ...EMPTY_ROLE_FORM });
                  }}
                >
                  Cancel
                </button>
              )}
            </div>
          </form>

          <div className="r2s-card overflow-hidden">
            <table className="table table-sm table-hover align-middle mb-0">
              <thead className="table-light">
                <tr><th>Role / Designation</th><th>Annual CTC</th><th>Monthly Gross</th><th>Basic</th><th>Variable / Joining</th><th>State</th><th className="text-end">Actions</th></tr>
              </thead>
              <tbody>
                {roleTemplates.map((t) => (
                  <tr key={t.id}>
                    <td className="small fw-semibold">
                      {t.designation_title} <span className="text-muted font-monospace">({t.designation_code})</span>
                    </td>
                    <td className="small">₹{t.ctc_annual}</td>
                    <td className="small fw-semibold">₹{t.monthly_gross_fixed}</td>
                    <td className="small">₹{t.basic_monthly}</td>
                    <td className="small">Var ₹{t.variable_pay_annual} / Join ₹{t.joining_bonus}</td>
                    <td className="small">{t.work_state}</td>
                    <td className="text-end">
                      <div className="btn-group btn-group-sm">
                        <button type="button" className="btn btn-outline-primary" onClick={() => editRoleTpl(t)} title="Edit Template"><Pencil size={13} /></button>
                        <button type="button" className="btn btn-outline-danger" onClick={() => deleteRoleTpl(t)} title="Delete Template"><Trash2 size={13} /></button>
                      </div>
                    </td>
                  </tr>
                ))}
                {roleTemplates.length === 0 && (
                  <tr><td colSpan={7} className="text-center text-muted py-4 small">No role-wise compensation templates created yet.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
};
