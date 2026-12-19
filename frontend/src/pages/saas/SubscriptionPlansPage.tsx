import React, { useEffect, useState } from "react";
import api from "../../services/api";
import { SubscriptionPlan } from "../../types";
import { StatusBadge } from "../../components/StatusBadge";

export const SubscriptionPlansPage: React.FC = () => {
  const [plans, setPlans] = useState<SubscriptionPlan[]>([]);
  const [showForm, setShowForm] = useState(false);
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

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/saas/plans/", {
      ...form,
      enabled_modules: ["CORE_HR", "ATTENDANCE", "LEAVE", "PAYROLL"],
    });
    setShowForm(false);
    loadPlans();
  };

  return (
    <div>
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h4 className="fw-bold mb-1">Subscription Plans</h4>
          <p className="text-muted small mb-0">Per-employee monthly and annual SaaS pricing</p>
        </div>
        <button onClick={() => setShowForm(!showForm)} className="btn btn-primary">
          {showForm ? "Close" : "+ New Plan"}
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleCreate} className="r2s-card p-4 mb-4">
          <div className="row g-3">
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
          <button type="submit" className="btn btn-primary mt-3">Save Plan</button>
        </form>
      )}

      <div className="row g-3">
        {plans.map((p) => (
          <div className="col-md-4" key={p.id}>
            <div className="r2s-card p-4 h-100">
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
              <div className="d-flex flex-wrap gap-1">
                {p.enabled_modules.map((m) => (
                  <span key={m} className="badge bg-light text-dark border">{m}</span>
                ))}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
