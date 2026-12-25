import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Clock, LogIn, LogOut, CheckCircle, AlertTriangle, Download, FileClock } from "lucide-react";
import api from "../../services/api";
import { useAuth } from "../../contexts/AuthContext";
import { StatCard } from "../../components/StatCard";
import { StatusBadge } from "../../components/StatusBadge";
import { downloadAuthorizedCsv } from "../../utils/download";

export const AttendanceDashboardPage: React.FC<{ mode?: "admin" | "ess" }> = ({ mode = "admin" }) => {
  const { hasPermission } = useAuth();
  const isEssMode = mode === "ess";
  const [ess, setEss] = useState<any>(null);
  const [summary, setSummary] = useState<any>(null);
  const [logs, setLogs] = useState<any[]>([]);
  const [regs, setRegs] = useState<any[]>([]);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const [regForm, setRegForm] = useState({
    attendance_date: new Date().toISOString().slice(0, 10),
    check_in_time: "09:30",
    check_out_time: "18:30",
    reason: "",
  });

  const canViewAll = !isEssMode && (hasPermission("manage_attendance") || hasPermission("approve_leave"));
  const canManage = !isEssMode && hasPermission("manage_attendance");

  const load = useCallback(async () => {
    const essRes = await api.get("/company/time/ess/");
    setEss(essRes.data);

    if (canViewAll) {
      const [sumRes, logRes, regRes] = await Promise.all([
        api.get("/company/time/logs/summary/"),
        api.get("/company/time/logs/"),
        api.get("/company/time/regularizations/"),
      ]);
      setSummary(sumRes.data.data);
      setLogs(logRes.data.results || []);
      setRegs(regRes.data.results || []);
    } else if (hasPermission("view_attendance")) {
      const regRes = await api.get("/company/time/regularizations/");
      setRegs(regRes.data.results || []);
    }
  }, [canViewAll, hasPermission]);

  useEffect(() => {
    load();
  }, [load]);

  const handlePunch = async (action: "punch_in" | "punch_out") => {
    setMsg("");
    setErr("");
    try {
      await api.post("/company/time/ess/", { action, source: "Web" });
      setMsg(action === "punch_in" ? "Punched in successfully." : "Punched out successfully.");
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Punch action failed.");
    }
  };

  const handleRegSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!ess?.employee?.id) return;
    setMsg("");
    setErr("");
    try {
      await api.post("/company/time/regularizations/", {
        employee: ess.employee.id,
        attendance_date: regForm.attendance_date,
        requested_check_in: `${regForm.attendance_date}T${regForm.check_in_time}:00`,
        requested_check_out: `${regForm.attendance_date}T${regForm.check_out_time}:00`,
        reason: regForm.reason,
      });
      setMsg("Regularization request submitted.");
      setRegForm({ ...regForm, reason: "" });
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to submit regularization.");
    }
  };

  const reviewReg = async (id: number, approve: boolean) => {
    await api.post(`/company/time/regularizations/${id}/review/`, { approve });
    load();
  };

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">{isEssMode ? "My Attendance & Regularization" : "Attendance & Time Tracking (HR Admin)"}</h4>
          <p className="text-muted small mb-0">
            {isEssMode ? "Daily check-in/out, personal logs, and attendance regularization requests" : "Team attendance summary, logs, CSV export, and regularization approvals"}
          </p>
        </div>
        <Link to={isEssMode ? "/company/my-timesheets" : "/company/timesheets"} className="btn btn-sm btn-outline-primary d-flex align-items-center gap-2">
          <FileClock size={15} /> {isEssMode ? "My Timesheets" : "Log / Review Timesheets"}
        </Link>
      </div>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      {ess?.employee && (
        <div className="r2s-card p-4 mb-4 d-flex flex-wrap justify-content-between align-items-center gap-3">
          <div>
            <h6 className="fw-bold mb-1">Today&apos;s Attendance — {ess.employee.full_name}</h6>
            <div className="small text-muted">
              {ess.today ? (
                <>
                  Check In: <strong>{ess.today.check_in ? new Date(ess.today.check_in).toLocaleTimeString() : "—"}</strong>
                  {" · "}
                  Check Out: <strong>{ess.today.check_out ? new Date(ess.today.check_out).toLocaleTimeString() : "—"}</strong>
                  {" · "}
                  Hours: <strong>{ess.today.work_hours}h</strong>
                </>
              ) : (
                "You have not punched in yet today."
              )}
            </div>
          </div>
          <div className="d-flex gap-2">
            <button
              onClick={() => handlePunch("punch_in")}
              disabled={Boolean(ess.today?.check_in)}
              className="btn btn-primary d-flex align-items-center gap-2"
            >
              <LogIn size={16} /> Punch In
            </button>
            <button
              onClick={() => handlePunch("punch_out")}
              disabled={!ess.today?.check_in || Boolean(ess.today?.check_out)}
              className="btn btn-outline-danger d-flex align-items-center gap-2"
            >
              <LogOut size={16} /> Punch Out
            </button>
          </div>
        </div>
      )}

      {summary && (
        <div className="row g-3 mb-4">
          <div className="col-sm-6 col-xl-3">
            <StatCard title="Checked In Today" value={summary.total_checked_in} icon={<Clock size={20} />} />
          </div>
          <div className="col-sm-6 col-xl-3">
            <StatCard title="On Time (Present)" value={summary.present} icon={<CheckCircle size={20} />} accentClass="bg-success-subtle text-success" />
          </div>
          <div className="col-sm-6 col-xl-3">
            <StatCard title="Late Arrivals" value={summary.late} icon={<AlertTriangle size={20} />} accentClass="bg-warning-subtle text-warning-emphasis" />
          </div>
          <div className="col-sm-6 col-xl-3">
            <StatCard title="Half Day" value={summary.half_day} icon={<Clock size={20} />} accentClass="bg-info-subtle text-info-emphasis" />
          </div>
        </div>
      )}

      <div className="row g-4">
        <div className="col-lg-8">
          <div className="r2s-card p-4 h-100">
            <div className="d-flex justify-content-between align-items-center mb-3">
              <h6 className="fw-bold mb-0">{canViewAll ? "Company Attendance Logs" : "My Attendance Logs"}</h6>
              {canViewAll && (
                <button
                  type="button"
                  onClick={() => downloadAuthorizedCsv("/company/time/logs/export-csv/", "attendance_report.csv")}
                  className="btn btn-sm btn-outline-primary d-flex align-items-center gap-1"
                >
                  <Download size={14} /> Export CSV
                </button>
              )}
            </div>
            <div className="table-responsive">
              <table className="table table-sm align-middle mb-0">
                <thead className="table-light">
                  <tr><th>Date</th><th>Employee</th><th>Check In</th><th>Check Out</th><th>Hours</th><th>Status</th></tr>
                </thead>
                <tbody>
                  {(canViewAll ? logs : ess?.logs || []).map((l: any) => (
                    <tr key={l.id}>
                      <td className="small">{l.attendance_date}</td>
                      <td className="small fw-medium">{l.employee_name || ess?.employee?.full_name}</td>
                      <td className="small">{l.check_in ? new Date(l.check_in).toLocaleTimeString() : "—"}</td>
                      <td className="small">{l.check_out ? new Date(l.check_out).toLocaleTimeString() : "—"}</td>
                      <td className="small">{l.work_hours}h</td>
                      <td><StatusBadge status={l.status === "Present" ? "Active" : l.status === "Late" ? "Pending" : l.status} /></td>
                    </tr>
                  ))}
                  {(canViewAll ? logs : ess?.logs || []).length === 0 && (
                    <tr><td colSpan={6} className="text-center text-muted small py-3">No attendance logs yet.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <div className="col-lg-4">
          {ess?.employee && (
            <form onSubmit={handleRegSubmit} className="r2s-card p-4 mb-4">
              <h6 className="fw-bold mb-3">Request Regularization</h6>
              <div className="mb-2">
                <label className="form-label small fw-medium">Date</label>
                <input type="date" required className="form-control form-control-sm" value={regForm.attendance_date} onChange={(e) => setRegForm({ ...regForm, attendance_date: e.target.value })} />
              </div>
              <div className="row g-2 mb-2">
                <div className="col-6">
                  <label className="form-label small fw-medium">In Time</label>
                  <input type="time" required className="form-control form-control-sm" value={regForm.check_in_time} onChange={(e) => setRegForm({ ...regForm, check_in_time: e.target.value })} />
                </div>
                <div className="col-6">
                  <label className="form-label small fw-medium">Out Time</label>
                  <input type="time" required className="form-control form-control-sm" value={regForm.check_out_time} onChange={(e) => setRegForm({ ...regForm, check_out_time: e.target.value })} />
                </div>
              </div>
              <div className="mb-3">
                <label className="form-label small fw-medium">Reason *</label>
                <textarea required rows={2} className="form-control form-control-sm" value={regForm.reason} onChange={(e) => setRegForm({ ...regForm, reason: e.target.value })} />
              </div>
              <button type="submit" className="btn btn-sm btn-primary w-100">Submit Request</button>
            </form>
          )}

          {canManage ? (
            <div className="r2s-card p-4">
              <h6 className="fw-bold mb-3">Regularization Queue</h6>
              {regs.filter((r) => r.status === "Pending").map((r) => (
                <div key={r.id} className="border-bottom pb-2 mb-2 small">
                  <div className="fw-semibold">{r.employee_name} · {r.attendance_date}</div>
                  <div className="text-muted mb-2">{r.reason}</div>
                  <div className="d-flex gap-2">
                    <button onClick={() => reviewReg(r.id, true)} className="btn btn-sm btn-success py-0 px-2">Approve</button>
                    <button onClick={() => reviewReg(r.id, false)} className="btn btn-sm btn-outline-danger py-0 px-2">Reject</button>
                  </div>
                </div>
              ))}
              {regs.filter((r) => r.status === "Pending").length === 0 && (
                <div className="text-muted small">No pending regularizations.</div>
              )}
            </div>
          ) : (
            <div className="r2s-card p-4">
              <h6 className="fw-bold mb-3">My Regularization Requests</h6>
              {regs.map((r) => (
                <div key={r.id} className="border-bottom pb-2 mb-2 small d-flex justify-content-between align-items-center">
                  <div>
                    <div className="fw-semibold">{r.attendance_date}</div>
                    <div className="text-muted">{r.reason}</div>
                  </div>
                  <StatusBadge status={r.status} />
                </div>
              ))}
              {regs.length === 0 && <div className="text-muted small">No regularization requests yet.</div>}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
