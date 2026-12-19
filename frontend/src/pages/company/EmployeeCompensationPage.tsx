import React, { useEffect, useState } from "react";
import api from "../../services/api";

export const EmployeeCompensationPage: React.FC = () => {
  const [comps, setComps] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [msg, setMsg] = useState("");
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

  const load = () => {
    api.get("/company/payroll/compensations/").then((res) => setComps(res.data.results || []));
    api.get("/company/hr/employees/").then((res) => {
      const list = res.data.results || [];
      setEmployees(list);
      if (list.length && !form.employee) setForm((f) => ({ ...f, employee: String(list[0].id) }));
    });
  };

  useEffect(() => {
    load();
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    await api.post("/company/payroll/compensations/", { ...form, employee: Number(form.employee) });
    setMsg("Compensation structure assigned.");
    load();
  };

  return (
    <div>
      <h4 className="fw-bold mb-1">Employee Compensation &amp; Salary Setup</h4>
      <p className="text-muted small mb-4">Configure CTC, earnings components, tax regime, and statutory applicability</p>
      {msg && <div className="alert alert-success py-2 small">{msg}</div>}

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
    </div>
  );
};
