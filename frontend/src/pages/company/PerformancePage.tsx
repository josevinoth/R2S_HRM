import React, { useCallback, useEffect, useState } from "react";
import api from "../../services/api";
import { useAuth } from "../../contexts/AuthContext";
import { StatusBadge } from "../../components/StatusBadge";

export const PerformancePage: React.FC<{ mode?: "admin" | "ess" }> = ({ mode = "admin" }) => {
  const { hasPermission } = useAuth();
  const isEssMode = mode === "ess";
  const canManage = !isEssMode && hasPermission("manage_performance");

  const [cycles, setCycles] = useState<any[]>([]);
  const [goals, setGoals] = useState<any[]>([]);
  const [reviews, setReviews] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [cycleForm, setCycleForm] = useState({ name: "FY 2026-27 Annual Appraisal", financial_year: "2026-2027", start_date: "2026-04-01", end_date: "2027-03-31" });
  const [goalForm, setGoalForm] = useState({ cycle: "", employee: "", title: "", weightage: "25.00", progress_percent: 20 });
  const [selfRatings, setSelfRatings] = useState<Record<number, { self_rating: string; self_comments: string }>>({});
  const [msg, setMsg] = useState("");

  const load = useCallback(() => {
    api.get("/company/ops/goals/").then((res) => setGoals(res.data.results || []));
    api.get("/company/ops/reviews/").then((res) => setReviews(res.data.results || []));
    if (canManage) {
      api.get("/company/ops/cycles/").then((res) => {
        const list = res.data.results || [];
        setCycles(list);
        if (list.length && !goalForm.cycle) setGoalForm((f) => ({ ...f, cycle: String(list[0].id) }));
      });
      api.get("/company/hr/employees/").then((res) => {
        const list = res.data.results || [];
        setEmployees(list);
        if (list.length && !goalForm.employee) setGoalForm((f) => ({ ...f, employee: String(list[0].id) }));
      });
    }
  }, [canManage]);

  useEffect(() => {
    load();
  }, [load]);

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

  const submitSelfReview = async (revId: number) => {
    const draft = selfRatings[revId] || { self_rating: "4.0", self_comments: "" };
    await api.post(`/company/ops/reviews/${revId}/self-review/`, draft);
    setMsg("Self-appraisal submitted.");
    load();
  };

  return (
    <div>
      <h4 className="fw-bold mb-1">{isEssMode ? "My Goals & Performance Reviews" : "Performance & OKRs (HR Admin)"}</h4>
      <p className="text-muted small mb-4">
        {isEssMode
          ? "Track progress on your assigned OKR goals and submit your self-appraisal"
          : "Appraisal cycles, employee goal assignments, and company-wide progress tracking"}
      </p>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}

      <div className="row g-4 mb-4">
        {canManage && (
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
        )}

        <div className={canManage ? "col-lg-7" : "col-12"}>
          <div className="r2s-card p-4 h-100">
            <h6 className="fw-bold mb-3">{canManage ? "Assign Employee Goal" : "My Assigned Goals & OKRs"}</h6>
            {canManage && (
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
            )}

            <table className="table table-sm mb-0">
              <thead className="table-light"><tr>{canManage && <th>Employee</th>}<th>Goal</th><th>Progress</th><th>Status</th></tr></thead>
              <tbody>
                {goals.map((g) => (
                  <tr key={g.id}>
                    {canManage && <td className="small fw-medium">{g.employee_name}</td>}
                    <td className="small">{g.title} ({g.weightage}%)</td>
                    <td style={{ width: 150 }}>
                      <input type="range" min={0} max={100} step={10} className="form-range" value={g.progress_percent} onChange={(e) => updateProgress(g.id, Number(e.target.value))} />
                      <small className="text-muted">{g.progress_percent}%</small>
                    </td>
                    <td><StatusBadge status={g.status === "Completed" ? "Active" : "Pending"} /></td>
                  </tr>
                ))}
                {goals.length === 0 && (
                  <tr><td colSpan={canManage ? 4 : 3} className="text-center text-muted small py-3">No goals assigned yet.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {isEssMode && (
        <div className="r2s-card p-4">
          <h6 className="fw-bold mb-3">My Appraisal Reviews</h6>
          <div className="table-responsive">
            <table className="table table-sm align-middle mb-0">
              <thead className="table-light">
                <tr><th>Cycle</th><th>Self Rating</th><th>Manager Rating</th><th>Status</th><th className="text-end">Self Appraisal</th></tr>
              </thead>
              <tbody>
                {reviews.map((r) => (
                  <tr key={r.id}>
                    <td className="small fw-medium">{r.cycle_name}</td>
                    <td className="small">{r.self_rating ?? "—"}</td>
                    <td className="small">{r.manager_rating ?? "—"}</td>
                    <td><StatusBadge status={r.status} /></td>
                    <td className="text-end">
                      {r.status === "Pending" ? (
                        <div className="d-inline-flex gap-2">
                          <input
                            type="number"
                            step="0.5"
                            min="1"
                            max="5"
                            className="form-control form-control-sm"
                            style={{ width: 75 }}
                            placeholder="1-5"
                            value={selfRatings[r.id]?.self_rating ?? "4.0"}
                            onChange={(e) =>
                              setSelfRatings({
                                ...selfRatings,
                                [r.id]: { self_rating: e.target.value, self_comments: selfRatings[r.id]?.self_comments || "" },
                              })
                            }
                          />
                          <button type="button" className="btn btn-sm btn-primary" onClick={() => submitSelfReview(r.id)}>
                            Submit
                          </button>
                        </div>
                      ) : (
                        <span className="small text-muted">Submitted</span>
                      )}
                    </td>
                  </tr>
                ))}
                {reviews.length === 0 && (
                  <tr><td colSpan={5} className="text-center text-muted small py-3">No appraisal reviews scheduled yet.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
