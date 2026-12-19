import React, { useEffect, useState } from "react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";

export const PerformancePage: React.FC = () => {
  const [cycles, setCycles] = useState<any[]>([]);
  const [goals, setGoals] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [cycleForm, setCycleForm] = useState({ name: "FY 2026-27 Annual Appraisal", financial_year: "2026-2027", start_date: "2026-04-01", end_date: "2027-03-31" });
  const [goalForm, setGoalForm] = useState({ cycle: "", employee: "", title: "", weightage: "25.00", progress_percent: 20 });

  const load = () => {
    api.get("/company/ops/cycles/").then((res) => {
      const list = res.data.results || [];
      setCycles(list);
      if (list.length && !goalForm.cycle) setGoalForm((f) => ({ ...f, cycle: String(list[0].id) }));
    });
    api.get("/company/ops/goals/").then((res) => setGoals(res.data.results || []));
    api.get("/company/hr/employees/").then((res) => {
      const list = res.data.results || [];
      setEmployees(list);
      if (list.length && !goalForm.employee) setGoalForm((f) => ({ ...f, employee: String(list[0].id) }));
    });
  };

  useEffect(() => {
    load();
  }, []);

  const createCycle = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/company/ops/cycles/", cycleForm);
    load();
  };

  const createGoal = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/company/ops/goals/", {
      ...goalForm,
      cycle: Number(goalForm.cycle),
      employee: Number(goalForm.employee),
    });
    setGoalForm({ ...goalForm, title: "" });
    load();
  };

  const updateProgress = async (id: number, progress: number) => {
    await api.patch(`/company/ops/goals/${id}/`, {
      progress_percent: progress,
      status: progress >= 100 ? "Completed" : "In Progress",
    });
    load();
  };

  return (
    <div>
      <h4 className="fw-bold mb-1">Performance &amp; OKRs</h4>
      <p className="text-muted small mb-4">Appraisal cycles, employee goals, and progress tracking</p>

      <div className="row g-4 mb-4">
        <div className="col-lg-5">
          <div className="r2s-card p-4 h-100">
            <h6 className="fw-bold mb-3">Appraisal Cycles</h6>
            <form onSubmit={createCycle} className="row g-2 mb-3">
              <div className="col-12"><input className="form-control form-control-sm" required value={cycleForm.name} onChange={(e) => setCycleForm({ ...cycleForm, name: e.target.value })} /></div>
              <div className="col-4"><input className="form-control form-control-sm" value={cycleForm.financial_year} onChange={(e) => setCycleForm({ ...cycleForm, financial_year: e.target.value })} /></div>
              <div className="col-4"><input type="date" className="form-control form-control-sm" value={cycleForm.start_date} onChange={(e) => setCycleForm({ ...cycleForm, start_date: e.target.value })} /></div>
              <div className="col-4"><button type="submit" className="btn btn-sm btn-primary w-100">Create Cycle</button></div>
            </form>
            {cycles.map((c) => (
              <div key={c.id} className="d-flex justify-content-between py-2 border-bottom small">
                <span className="fw-medium">{c.name}</span>
                <StatusBadge status={c.status} />
              </div>
            ))}
          </div>
        </div>

        <div className="col-lg-7">
          <div className="r2s-card p-4 h-100">
            <h6 className="fw-bold mb-3">Assign Employee Goal</h6>
            <form onSubmit={createGoal} className="row g-2 mb-3">
              <div className="col-md-4">
                <select className="form-select form-select-sm" value={goalForm.cycle} onChange={(e) => setGoalForm({ ...goalForm, cycle: e.target.value })}>
                  {cycles.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
              </div>
              <div className="col-md-4">
                <select className="form-select form-select-sm" value={goalForm.employee} onChange={(e) => setGoalForm({ ...goalForm, employee: e.target.value })}>
                  {employees.map((e) => <option key={e.id} value={e.id}>{e.full_name}</option>)}
                </select>
              </div>
              <div className="col-md-4"><input className="form-control form-control-sm" placeholder="Goal Title *" required value={goalForm.title} onChange={(e) => setGoalForm({ ...goalForm, title: e.target.value })} /></div>
              <div className="col-md-3"><input type="number" className="form-control form-control-sm" placeholder="Weightage %" value={goalForm.weightage} onChange={(e) => setGoalForm({ ...goalForm, weightage: e.target.value })} /></div>
              <div className="col-md-3"><button type="submit" disabled={!cycles.length || !employees.length} className="btn btn-sm btn-primary w-100">Add Goal</button></div>
            </form>

            <table className="table table-sm mb-0">
              <thead className="table-light"><tr><th>Employee</th><th>Goal</th><th>Progress</th><th>Status</th></tr></thead>
              <tbody>
                {goals.map((g) => (
                  <tr key={g.id}>
                    <td className="small fw-medium">{g.employee_name}</td>
                    <td className="small">{g.title} ({g.weightage}%)</td>
                    <td style={{ width: 150 }}>
                      <input type="range" min={0} max={100} step={10} className="form-range" value={g.progress_percent} onChange={(e) => updateProgress(g.id, Number(e.target.value))} />
                      <small className="text-muted">{g.progress_percent}%</small>
                    </td>
                    <td><StatusBadge status={g.status === "Completed" ? "Active" : "Pending"} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};
