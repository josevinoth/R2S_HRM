import React, { useEffect, useState } from "react";
import api from "../../services/api";
import { SubscriptionPlan } from "../../types";
import { StatusBadge } from "../../components/StatusBadge";

const MODULE_GROUPS = [
  { group: "Core & Time", modules: ["CORE_HR", "ATTENDANCE", "LEAVE", "DOCUMENTS"] },
  { group: "Payroll & Finance", modules: ["PAYROLL", "EXPENSES"] },
  { group: "Talent & Enterprise", modules: ["RECRUITMENT", "PERFORMANCE", "ASSETS", "OFFBOARDING", "LEARNING", "REPORTS"] },
];

export const SubscriptionPlansPage: React.FC = () => {
  const [plans, setPlans] = useState<SubscriptionPlan[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [editingPlanId, setEditingPlanId] = useState<number | null>(null);
  const [selectedModules, setSelectedModules] = useState<string[]>(["CORE_HR", "ATTENDANCE", "LEAVE"]);
  const [form, setForm] = useState({
    plan_name: "",
    plan_code: "",
    monthly_price_per_employee: "125.00",
    annual_price_per_employee: "105.00",
    minimum_employee_count: 10,
    maximum_employee_count: 5000,
    trial_days: 14,
    support_level: "Standard Business Support",
  });

  const loadPlans = () => {
    api.get("/saas/plans/").then((res) => setPlans(res.data.results || []));
  };

  useEffect(() => {
    loadPlans();
  }, []);

  const toggleModule = (mod: string) => {
    setSelectedModules((prev) => (prev.includes(mod) ? prev.filter((m) => m !== mod) : [...prev, mod]));
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    const payload = { ...form, enabled_modules: selectedModules };
    if (editingPlanId) {
      await api.patch(`/saas/plans/${editingPlanId}/`, payload);
    } else {
      await api.post("/saas/plans/", payload);
    }
    setShowForm(false);
    setEditingPlanId(null);
    loadPlans();
  };

  const startEdit = (p: SubscriptionPlan) => {
    setEditingPlanId(p.id);
    setForm({
      plan_name: p.plan_name,
      plan_code: p.plan_code,
      monthly_price_per_employee: p.monthly_price_per_employee,
      annual_price_per_employee: p.annual_price_per_employee,
      minimum_employee_count: p.minimum_employee_count,
      maximum_employee_count: p.maximum_employee_count,
      trial_days: p.trial_days,
      support_level: p.support_level,
    });
    setSelectedModules(p.enabled_modules || []);
    setShowForm(true);
  };

  return (
    <div>
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h4 className="fw-bold mb-1">Subscription Plans</h4>
          <p className="text-muted small mb-0">Per-employee pricing and grouped module entitlements</p>
        </div>
        <button
          onClick={() => {
            setEditingPlanId(null);
            setSelectedModules(["CORE_HR", "ATTENDANCE", "LEAVE"]);
            setShowForm(!showForm);
          }}
          className="btn btn-primary"
        >
          {showForm ? "Close" : "+ New Plan"}
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleSave} className="r2s-card p-4 mb-4">
          <h6 className="fw-bold mb-3">{editingPlanId ? "Edit Subscription Plan" : "Create Subscription Plan"}</h6>
          <div className="row g-3 mb-3">
            <div className="col-md-4">
              <label className="form-label small fw-medium">Plan Name</label>
              <input className="form-control" required value={form.plan_name} onChange={(e) => setForm({ ...form, plan_name: e.target.value })} />
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-medium">Plan Code</label>
              <input className="form-control" required value={form.plan_code} onChange={(e) => setForm({ ...form, plan_code: e.target.value.toUpperCase() })} />
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-medium">Support Level</label>
              <input className="form-control" value={form.support_level} onChange={(e) => setForm({ ...form, support_level: e.target.value })} />
            </div>
            <div className="col-md-3">
              <label className="form-label small fw-medium">Monthly / Emp (₹)</label>
              <input type="number" step="0.01" className="form-control" value={form.monthly_price_per_employee} onChange={(e) => setForm({ ...form, monthly_price_per_employee: e.target.value })} />
            </div>
            <div className="col-md-3">
              <label className="form-label small fw-medium">Annual / Emp (₹)</label>
              <input type="number" step="0.01" className="form-control" value={form.annual_price_per_employee} onChange={(e) => setForm({ ...form, annual_price_per_employee: e.target.value })} />
            </div>
            <div className="col-md-3">
              <label className="form-label small fw-medium">Min Employees</label>
              <input type="number" className="form-control" value={form.minimum_employee_count} onChange={(e) => setForm({ ...form, minimum_employee_count: Number(e.target.value) })} />
            </div>
            <div className="col-md-3">
              <label className="form-label small fw-medium">Trial Days</label>
              <input type="number" className="form-control" value={form.trial_days} onChange={(e) => setForm({ ...form, trial_days: Number(e.target.value) })} />
            </div>
          </div>

          <label className="form-label small fw-bold">Included Module Groups</label>
          <div className="row g-3 mb-3">
            {MODULE_GROUPS.map((grp) => (
              <div className="col-md-4" key={grp.group}>
                <div className="border rounded-3 p-2 bg-light h-100">
                  <div className="small fw-semibold mb-2 text-primary">{grp.group}</div>
                  {grp.modules.map((m) => (
                    <label className="form-check small mb-1" key={m}>
                      <input type="checkbox" className="form-check-input" checked={selectedModules.includes(m)} onChange={() => toggleModule(m)} />
                      <span className="form-check-label">{m}</span>
                    </label>
                  ))}
                </div>
              </div>
            ))}
          </div>

          <button type="submit" className="btn btn-primary">{editingPlanId ? "Update Plan" : "Save Plan"}</button>
        </form>
      )}

      <div className="row g-3">
        {plans.map((p) => (
          <div className="col-md-4" key={p.id}>
            <div className="r2s-card p-4 h-100 d-flex flex-column">
              <div className="d-flex justify-content-between align-items-start mb-2">
                <div>
                  <h5 className="fw-bold mb-0">{p.plan_name}</h5>
                  <small className="text-muted">{p.plan_code}</small>
                </div>
                <StatusBadge status={p.is_active ? "Active" : "Inactive"} />
              </div>
              <div className="my-3">
                <span className="fs-4 fw-bold text-primary">₹{p.monthly_price_per_employee}</span>
                <span className="text-muted small"> / employee / month</span>
                <div className="small text-muted">Annual: ₹{p.annual_price_per_employee} / emp / mo</div>
              </div>
              <div className="small text-muted mb-2">
                Employees: {p.minimum_employee_count} – {p.maximum_employee_count} · Trial: {p.trial_days}d
              </div>
              <div className="d-flex flex-wrap gap-1 mb-3">
                {p.enabled_modules.map((m) => (
                  <span key={m} className="badge bg-light text-dark border">{m}</span>
                ))}
              </div>
              <div className="mt-auto">
                <button onClick={() => startEdit(p)} className="btn btn-sm btn-outline-primary w-100">
                  Edit Modules &amp; Pricing
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
