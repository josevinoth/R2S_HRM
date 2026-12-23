import React, { useCallback, useEffect, useState } from "react";
import { Download } from "lucide-react";
import api from "../../services/api";
import { useAuth } from "../../contexts/AuthContext";
import { StatusBadge } from "../../components/StatusBadge";
import { downloadAuthorizedCsv } from "../../utils/download";

export const LeaveManagementPage: React.FC<{ mode?: "admin" | "ess" }> = ({ mode = "admin" }) => {
  const { hasPermission } = useAuth();
  const isEssMode = mode === "ess";
  const [ess, setEss] = useState<any>(null);
  const [leaveTypes, setLeaveTypes] = useState<any[]>([]);
  const [allRequests, setAllRequests] = useState<any[]>([]);
  const [compOffs, setCompOffs] = useState<any[]>([]);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const [applyForm, setApplyForm] = useState({
    leave_type: "",
    start_date: "",
    end_date: "",
    is_half_day: false,
    reason: "",
  });

  const [typeForm, setTypeForm] = useState({ name: "", code: "", annual_quota: "12.00" });
  const [compForm, setCompForm] = useState({
    worked_date: new Date().toISOString().slice(0, 10),
    hours_worked: "8.00",
    days_credited: "1.00",
    reason: "",
  });

  const canApprove = !isEssMode && hasPermission("approve_leave");
  const canManage = !isEssMode && hasPermission("manage_leave");

  const load = useCallback(async () => {
    const [essRes, typeRes, compRes] = await Promise.all([
      api.get("/company/leaves/ess/"),
      api.get("/company/leaves/types/"),
      api.get("/company/leaves/comp-offs/"),
    ]);
    setEss(essRes.data);
    setCompOffs(compRes.data.results || []);
    const types = typeRes.data.results || [];
    setLeaveTypes(types);
    if (types.length && !applyForm.leave_type) {
      setApplyForm((f) => ({ ...f, leave_type: String(types[0].id) }));
    }
    if (canApprove || canManage) {
      const reqRes = await api.get("/company/leaves/requests/");
      setAllRequests(reqRes.data.results || []);
    }
  }, [canApprove, canManage]);

  useEffect(() => {
    load();
  }, [load]);

  const handleApply = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      await api.post("/company/leaves/ess/", {
        ...applyForm,
        leave_type: Number(applyForm.leave_type),
        end_date: applyForm.is_half_day ? applyForm.start_date : applyForm.end_date,
      });
      setMsg("Leave request submitted.");
      setApplyForm({ ...applyForm, start_date: "", end_date: "", reason: "" });
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to apply leave.");
    }
  };

  const handleCreateType = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/company/leaves/types/", typeForm);
    setTypeForm({ name: "", code: "", annual_quota: "12.00" });
    load();
  };

  const handleReview = async (id: number, approve: boolean) => {
    await api.post(`/company/leaves/requests/${id}/review/`, { approve });
    load();
  };

  const handleCompOffSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      await api.post("/company/leaves/comp-offs/", compForm);
      setMsg("Comp-Off request submitted.");
      setCompForm({ ...compForm, reason: "" });
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to request Comp-Off.");
    }
  };

  const reviewCompOff = async (id: number, approve: boolean) => {
    await api.post(`/company/leaves/comp-offs/${id}/review/`, { approve });
    setMsg(approve ? "Comp-Off approved and credited to Compensatory Off balance." : "Comp-Off rejected.");
    load();
  };

  return (
    <div>
      <h4 className="fw-bold mb-1">{isEssMode ? "My Leaves & Comp-Off" : "Leave Management (HR Admin)"}</h4>
      <p className="text-muted small mb-4">
        {isEssMode
          ? "View leave balances, apply for leave, and submit Comp-Off requests"
          : "Approve team leave requests, configure leave types & quotas, and review Comp-Offs"}
      </p>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      {ess?.balances?.length > 0 && (
        <div className="row g-3 mb-4">
          {ess.balances.map((b: any) => (
            <div className="col-sm-6 col-md-3" key={b.id}>
              <div className="r2s-stat-card">
                <div className="small text-muted fw-medium">{b.leave_type_name} ({b.leave_type_code})</div>
                <div className="fs-4 fw-bold text-primary mt-1">{b.available} <span className="fs-6 text-muted fw-normal">days left</span></div>
                <div className="small text-muted mt-1">Used: {b.used} · Pending: {b.pending} · Total: {b.allocated}</div>
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="row g-4">
        {ess?.employee && (
          <div className="col-lg-4">
            <form onSubmit={handleApply} className="r2s-card p-4">
              <h6 className="fw-bold mb-3">Apply for Leave</h6>
              <div className="mb-2">
                <label className="form-label small fw-medium">Leave Type</label>
                <select className="form-select form-select-sm" value={applyForm.leave_type} onChange={(e) => setApplyForm({ ...applyForm, leave_type: e.target.value })}>
                  {leaveTypes.map((lt) => <option key={lt.id} value={lt.id}>{lt.name} ({lt.code})</option>)}
                </select>
              </div>
              <div className="mb-2 form-check">
                <input type="checkbox" className="form-check-input" id="halfDay" checked={applyForm.is_half_day} onChange={(e) => setApplyForm({ ...applyForm, is_half_day: e.target.checked })} />
                <label className="form-check-label small" htmlFor="halfDay">Half Day</label>
              </div>
              <div className="row g-2 mb-2">
                <div className="col-6">
                  <label className="form-label small fw-medium">From</label>
                  <input type="date" required className="form-control form-control-sm" value={applyForm.start_date} onChange={(e) => setApplyForm({ ...applyForm, start_date: e.target.value })} />
                </div>
                {!applyForm.is_half_day && (
                  <div className="col-6">
                    <label className="form-label small fw-medium">To</label>
                    <input type="date" required className="form-control form-control-sm" value={applyForm.end_date} onChange={(e) => setApplyForm({ ...applyForm, end_date: e.target.value })} />
                  </div>
                )}
              </div>
              <div className="mb-3">
                <label className="form-label small fw-medium">Reason *</label>
                <textarea required rows={2} className="form-control form-control-sm" value={applyForm.reason} onChange={(e) => setApplyForm({ ...applyForm, reason: e.target.value })} />
              </div>
              <button type="submit" disabled={!leaveTypes.length} className="btn btn-sm btn-primary w-100">Submit Leave Request</button>
            </form>
          </div>
        )}

        <div className={ess?.employee ? "col-lg-8" : "col-12"}>
          {isEssMode && (
            <div className="r2s-card p-4 mb-4">
              <h6 className="fw-bold mb-3">My Leave Applications</h6>
              <div className="table-responsive">
                <table className="table table-sm align-middle mb-0">
                  <thead className="table-light">
                    <tr><th>Type</th><th>Dates</th><th>Days</th><th>Reason</th><th>Status</th></tr>
                  </thead>
                  <tbody>
                    {(ess?.requests || []).map((r: any) => (
                      <tr key={r.id}>
                        <td className="small fw-medium">{r.leave_type_name}</td>
                        <td className="small">{r.start_date} → {r.end_date}</td>
                        <td className="small">{r.total_days}</td>
                        <td className="small text-muted">{r.reason}</td>
                        <td><StatusBadge status={r.status === "Approved" ? "Active" : r.status === "Rejected" ? "Suspended" : r.status} /></td>
                      </tr>
                    ))}
                    {(!ess?.requests || ess.requests.length === 0) && (
                      <tr><td colSpan={5} className="text-center text-muted small py-3">No leave requests submitted yet.</td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {(canApprove || canManage) && (
            <div className="r2s-card p-4 mb-4">
              <div className="d-flex justify-content-between align-items-center mb-3">
                <h6 className="fw-bold mb-0">Team Leave Approval Queue</h6>
                {canManage && (
                  <button
                    type="button"
                    onClick={() => downloadAuthorizedCsv("/company/leaves/requests/export-csv/", "leave_report.csv")}
                    className="btn btn-sm btn-outline-primary d-flex align-items-center gap-1"
                  >
                    <Download size={14} /> Export CSV
                  </button>
                )}
              </div>
              <div className="table-responsive">
                <table className="table table-sm align-middle mb-0">
                  <thead className="table-light">
                    <tr><th>Employee</th><th>Type</th><th>Dates</th><th>Days</th><th>Status</th><th className="text-end">Action</th></tr>
                  </thead>
                  <tbody>
                    {allRequests.map((r) => (
                      <tr key={r.id}>
                        <td className="small fw-medium">{r.employee_name}</td>
                        <td className="small">{r.leave_type_name}</td>
                        <td className="small">{r.start_date} → {r.end_date}</td>
                        <td className="small">{r.total_days}</td>
                        <td><StatusBadge status={r.status === "Approved" ? "Active" : r.status === "Rejected" ? "Suspended" : r.status} /></td>
                        <td className="text-end">
                          {r.status === "Pending" && canApprove && (
                            <div className="btn-group btn-group-sm">
                              <button onClick={() => handleReview(r.id, true)} className="btn btn-outline-success">Approve</button>
                              <button onClick={() => handleReview(r.id, false)} className="btn btn-outline-danger">Reject</button>
                            </div>
                          )}
                        </td>
                      </tr>
                    ))}
                    {allRequests.length === 0 && (
                      <tr><td colSpan={6} className="text-center text-muted small py-3">No leave requests.</td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {canManage && (
            <div className="r2s-card p-4">
              <h6 className="fw-bold mb-3">Leave Types &amp; Policies</h6>
              <form onSubmit={handleCreateType} className="row g-2 mb-3">
                <div className="col-4"><input className="form-control form-control-sm" placeholder="Name (e.g. Casual Leave)" required value={typeForm.name} onChange={(e) => setTypeForm({ ...typeForm, name: e.target.value })} /></div>
                <div className="col-3"><input className="form-control form-control-sm" placeholder="Code (CL)" required value={typeForm.code} onChange={(e) => setTypeForm({ ...typeForm, code: e.target.value.toUpperCase() })} /></div>
                <div className="col-3"><input type="number" step="0.5" className="form-control form-control-sm" placeholder="Annual Quota" required value={typeForm.annual_quota} onChange={(e) => setTypeForm({ ...typeForm, annual_quota: e.target.value })} /></div>
                <div className="col-2"><button type="submit" className="btn btn-sm btn-primary w-100">Add</button></div>
              </form>
              <div className="d-flex flex-wrap gap-2">
                {leaveTypes.map((lt) => (
                  <span key={lt.id} className="badge bg-light text-dark border px-3 py-2">
                    {lt.name} ({lt.code}) — {lt.annual_quota}d/yr
                  </span>
                ))}
              </div>
            </div>
          )}

          <div className="r2s-card p-4 mt-4">
            <h6 className="fw-bold mb-3">Compensatory Off (Comp-Off Credits)</h6>
            {ess?.employee && (
              <form onSubmit={handleCompOffSubmit} className="row g-2 mb-3 pb-3 border-bottom">
                <div className="col-md-3">
                  <input type="date" required className="form-control form-control-sm" value={compForm.worked_date} onChange={(e) => setCompForm({ ...compForm, worked_date: e.target.value })} />
                </div>
                <div className="col-md-2">
                  <input type="number" step="0.5" min="4" max="24" className="form-control form-control-sm" placeholder="Hrs" value={compForm.hours_worked} onChange={(e) => setCompForm({ ...compForm, hours_worked: e.target.value })} />
                </div>
                <div className="col-md-2">
                  <select className="form-select form-select-sm" value={compForm.days_credited} onChange={(e) => setCompForm({ ...compForm, days_credited: e.target.value })}>
                    <option value="1.00">1.0 Day</option>
                    <option value="0.50">0.5 Day</option>
                  </select>
                </div>
                <div className="col-md-3">
                  <input className="form-control form-control-sm" placeholder="Weekend / Holiday work reason *" required value={compForm.reason} onChange={(e) => setCompForm({ ...compForm, reason: e.target.value })} />
                </div>
                <div className="col-md-2">
                  <button type="submit" className="btn btn-sm btn-primary w-100">Request</button>
                </div>
              </form>
            )}
            <div className="table-responsive">
              <table className="table table-sm align-middle mb-0">
                <thead className="table-light">
                  <tr><th>Employee</th><th>Worked Date</th><th>Hours</th><th>Credit</th><th>Reason</th><th>Status</th><th className="text-end">Action</th></tr>
                </thead>
                <tbody>
                  {compOffs.map((c) => (
                    <tr key={c.id}>
                      <td className="small fw-medium">{c.employee_name}</td>
                      <td className="small">{c.worked_date}</td>
                      <td className="small">{c.hours_worked}h</td>
                      <td className="small fw-bold">{c.days_credited}d</td>
                      <td className="small">{c.reason}</td>
                      <td><StatusBadge status={c.status} /></td>
                      <td className="text-end">
                        {c.status === "Pending" && canApprove && (
                          <div className="btn-group btn-group-sm">
                            <button onClick={() => reviewCompOff(c.id, true)} className="btn btn-outline-success">Approve</button>
                            <button onClick={() => reviewCompOff(c.id, false)} className="btn btn-outline-danger">Reject</button>
                          </div>
                        )}
                      </td>
                    </tr>
                  ))}
                  {compOffs.length === 0 && (
                    <tr><td colSpan={7} className="text-center text-muted small py-3">No Comp-Off requests yet.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
