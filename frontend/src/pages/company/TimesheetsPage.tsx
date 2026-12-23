import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Clock3, FileClock, Plus, Send, Trash2, XCircle } from "lucide-react";
import api from "../../services/api";
import { useAuth } from "../../contexts/AuthContext";
import { StatusBadge } from "../../components/StatusBadge";

function getMondayISO(dateStr?: string): string {
  const base = dateStr ? new Date(dateStr + "T00:00:00") : new Date();
  const day = base.getDay();
  const diffToMon = day === 0 ? -6 : 1 - day;
  const mon = new Date(base.getFullYear(), base.getMonth(), base.getDate() + diffToMon);
  return mon.toISOString().slice(0, 10);
}

function calcTimeDiffHours(start: string, end: string): string {
  if (!start || !end) return "";
  const [sh, sm] = start.split(":").map(Number);
  const [eh, em] = end.split(":").map(Number);
  const diffMins = eh * 60 + em - (sh * 60 + sm);
  if (diffMins <= 0) return "";
  return (diffMins / 60).toFixed(2);
}

export const TimesheetsPage: React.FC<{ mode?: "admin" | "ess" }> = ({ mode = "admin" }) => {
  const { hasPermission } = useAuth();
  const isEssMode = mode === "ess";
  const canViewAll = !isEssMode && (hasPermission("manage_attendance") || hasPermission("approve_leave"));
  const canManage = !isEssMode && hasPermission("manage_attendance");

  const [tab, setTab] = useState<"entry" | "approvals" | "modes">("entry");
  const [timesheets, setTimesheets] = useState<any[]>([]);
  const [modes, setModes] = useState<any[]>([]);
  const [selectedTsId, setSelectedTsId] = useState<number | null>(null);
  const [weekDate, setWeekDate] = useState<string>(() => getMondayISO());
  const [selectedEmpId, setSelectedEmpId] = useState<string>("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const [entryForm, setEntryForm] = useState({
    work_date: new Date().toISOString().slice(0, 10),
    project_name: "General Work",
    task_description: "",
    start_time: "09:00",
    end_time: "18:00",
    hours_worked: "8.00",
    is_billable: true,
  });

  const loadData = useCallback(async () => {
    try {
      const tsRes = await api.get("/company/time/timesheets/");
      const rows = tsRes.data.results || [];
      setTimesheets(rows);
      if (rows.length > 0 && !selectedTsId) {
        setSelectedTsId(rows[0].id);
      }
      if (canManage) {
        const modeRes = await api.get("/company/time/timesheets/attendance-modes/");
        setModes(modeRes.data.results || []);
      }
    } catch {
      setErr("Failed to load timesheets.");
    }
  }, [canManage, selectedTsId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const activeTs = timesheets.find((t) => t.id === selectedTsId) || timesheets[0] || null;
  const nonBiometricEmps = modes.filter((m) => !m.biometric_enabled);

  const handleOpenWeek = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      const payload: any = { week_start_date: weekDate };
      if (selectedEmpId) payload.employee = Number(selectedEmpId);
      const res = await api.post("/company/time/timesheets/", payload);
      const created = res.data.data;
      setSelectedTsId(created.id);
      setEntryForm((prev) => ({ ...prev, work_date: created.week_start_date }));
      setMsg(`Opened timesheet for week ${created.week_start_date} to ${created.week_end_date}.`);
      await loadData();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Could not open weekly timesheet.");
    }
  };

  const handleAddEntry = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeTs) return;
    setMsg("");
    setErr("");
    try {
      await api.post(`/company/time/timesheets/${activeTs.id}/add-entry/`, {
        ...entryForm,
        start_time: entryForm.start_time || null,
        end_time: entryForm.end_time || null,
      });
      setMsg("Working hours logged.");
      setEntryForm((prev) => ({ ...prev, task_description: "" }));
      await loadData();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to log working hours.");
    }
  };

  const handleRemoveEntry = async (entryId: number) => {
    if (!activeTs) return;
    setMsg("");
    setErr("");
    try {
      await api.delete(`/company/time/timesheets/${activeTs.id}/entries/${entryId}/`);
      setMsg("Entry removed.");
      await loadData();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to remove entry.");
    }
  };

  const handleSubmitTs = async (tsId: number) => {
    setMsg("");
    setErr("");
    try {
      await api.post(`/company/time/timesheets/${tsId}/submit/`, {});
      setMsg("Timesheet submitted for HR/Manager approval.");
      await loadData();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to submit timesheet.");
    }
  };

  const handleReviewTs = async (tsId: number, approve: boolean) => {
    setMsg("");
    setErr("");
    try {
      await api.post(`/company/time/timesheets/${tsId}/review/`, { approve });
      setMsg(approve ? "Timesheet approved and synced to Attendance Logs." : "Timesheet rejected.");
      await loadData();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Review failed.");
    }
  };

  const toggleBiometric = async (empId: number, currentVal: boolean) => {
    setMsg("");
    setErr("");
    try {
      await api.post("/company/time/timesheets/attendance-modes/", {
        employee_id: empId,
        biometric_enabled: !currentVal,
      });
      setMsg(`Updated employee attendance mode to ${!currentVal ? "Biometric" : "Timesheet (Non-Biometric)"}.`);
      await loadData();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to update attendance mode.");
    }
  };

  return (
    <div>
      <div className="mb-4">
        <h4 className="fw-bold mb-1">{isEssMode ? "My Timesheets" : "Timesheets & Attendance Modes"}</h4>
        <p className="text-muted small mb-0">
          {isEssMode
            ? "Log and submit your weekly working hours for manager approval"
            : "Log daily working hours, review team timesheets, and configure Biometric vs Timesheet mode"}
        </p>
      </div>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      <ul className="nav nav-tabs mb-3">
        <li className="nav-item">
          <button className={`nav-link ${tab === "entry" ? "active fw-semibold" : ""}`} onClick={() => setTab("entry")}>
            <FileClock size={15} className="me-1" /> Weekly Timesheet Entry
          </button>
        </li>
        {canViewAll && (
          <li className="nav-item">
            <button className={`nav-link ${tab === "approvals" ? "active fw-semibold" : ""}`} onClick={() => setTab("approvals")}>
              <Clock3 size={15} className="me-1" /> Timesheet Queue ({timesheets.length})
            </button>
          </li>
        )}
        {canManage && (
          <li className="nav-item">
            <button className={`nav-link ${tab === "modes" ? "active fw-semibold" : ""}`} onClick={() => setTab("modes")}>
              Biometric vs Timesheet Mode ({modes.length})
            </button>
          </li>
        )}
      </ul>

      {tab === "entry" && (
        <div className="row g-4">
          <div className="col-lg-4">
            <form onSubmit={handleOpenWeek} className="r2s-card p-3 mb-3">
              <h6 className="fw-bold mb-3">Select / Start Week</h6>
              <div className="row g-2">
                {canManage && (
                  <div className="col-12">
                    <label className="form-label small mb-1">Employee (Biometric Not Enabled)</label>
                    <select
                      className="form-select form-select-sm"
                      value={selectedEmpId}
                      onChange={(e) => setSelectedEmpId(e.target.value)}
                    >
                      <option value="">My Profile / Select Employee...</option>
                      {nonBiometricEmps.map((emp) => (
                        <option key={emp.id} value={emp.id}>
                          {emp.employee_code} - {emp.full_name}
                        </option>
                      ))}
                    </select>
                  </div>
                )}
                <div className="col-12">
                  <label className="form-label small mb-1">Week Starting (Monday)</label>
                  <input
                    type="date"
                    className="form-control form-control-sm"
                    value={weekDate}
                    onChange={(e) => setWeekDate(e.target.value)}
                    required
                  />
                </div>
                <div className="col-12">
                  <button type="submit" className="btn btn-sm btn-primary w-100">
                    Open / Load Weekly Sheet
                  </button>
                </div>
              </div>
            </form>

            {activeTs && (activeTs.status === "Draft" || activeTs.status === "Rejected") && (
              <form onSubmit={handleAddEntry} className="r2s-card p-3">
                <h6 className="fw-bold mb-3">Log Daily Working Hours</h6>
                <div className="row g-2">
                  <div className="col-12">
                    <label className="form-label small mb-1">Date ({activeTs.week_start_date} – {activeTs.week_end_date})</label>
                    <input
                      type="date"
                      min={activeTs.week_start_date}
                      max={activeTs.week_end_date}
                      className="form-control form-control-sm"
                      value={entryForm.work_date}
                      onChange={(e) => setEntryForm({ ...entryForm, work_date: e.target.value })}
                      required
                    />
                  </div>
                  <div className="col-12">
                    <input
                      className="form-control form-control-sm"
                      placeholder="Project / Work Area"
                      value={entryForm.project_name}
                      onChange={(e) => setEntryForm({ ...entryForm, project_name: e.target.value })}
                      required
                    />
                  </div>
                  <div className="col-12">
                    <input
                      className="form-control form-control-sm"
                      placeholder="Task / Work Summary *"
                      value={entryForm.task_description}
                      onChange={(e) => setEntryForm({ ...entryForm, task_description: e.target.value })}
                      required
                    />
                  </div>
                  <div className="col-4">
                    <label className="form-label small mb-1">Start</label>
                    <input
                      type="time"
                      className="form-control form-control-sm"
                      value={entryForm.start_time}
                      onChange={(e) => {
                        const calc = calcTimeDiffHours(e.target.value, entryForm.end_time);
                        setEntryForm({ ...entryForm, start_time: e.target.value, hours_worked: calc || entryForm.hours_worked });
                      }}
                    />
                  </div>
                  <div className="col-4">
                    <label className="form-label small mb-1">End</label>
                    <input
                      type="time"
                      className="form-control form-control-sm"
                      value={entryForm.end_time}
                      onChange={(e) => {
                        const calc = calcTimeDiffHours(entryForm.start_time, e.target.value);
                        setEntryForm({ ...entryForm, end_time: e.target.value, hours_worked: calc || entryForm.hours_worked });
                      }}
                    />
                  </div>
                  <div className="col-4">
                    <label className="form-label small mb-1">Hours *</label>
                    <input
                      type="number"
                      step="0.25"
                      min="0.25"
                      max="24"
                      className="form-control form-control-sm"
                      value={entryForm.hours_worked}
                      onChange={(e) => setEntryForm({ ...entryForm, hours_worked: e.target.value })}
                      required
                    />
                  </div>
                  <div className="col-12">
                    <div className="form-check small">
                      <input
                        id="billableCheck"
                        type="checkbox"
                        className="form-check-input"
                        checked={entryForm.is_billable}
                        onChange={(e) => setEntryForm({ ...entryForm, is_billable: e.target.checked })}
                      />
                      <label htmlFor="billableCheck" className="form-check-label">Billable / Standard Shift Hours</label>
                    </div>
                  </div>
                  <div className="col-12">
                    <button type="submit" className="btn btn-sm btn-primary w-100">
                      <Plus size={15} className="me-1" /> Add Entry
                    </button>
                  </div>
                </div>
              </form>
            )}
          </div>

          <div className="col-lg-8">
            <div className="r2s-card p-3">
              {activeTs ? (
                <>
                  <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3 pb-2 border-bottom">
                    <div>
                      <h6 className="fw-bold mb-0">
                        {activeTs.employee_name} ({activeTs.employee_code})
                      </h6>
                      <small className="text-muted">
                        Week: {activeTs.week_start_date} to {activeTs.week_end_date} · Total:{" "}
                        <strong>{activeTs.total_hours}h</strong> (Billable: {activeTs.billable_hours}h)
                      </small>
                    </div>
                    <div className="d-flex align-items-center gap-2">
                      <StatusBadge status={activeTs.status} />
                      {(activeTs.status === "Draft" || activeTs.status === "Rejected") && (
                        <button
                          className="btn btn-sm btn-success"
                          onClick={() => handleSubmitTs(activeTs.id)}
                          disabled={!activeTs.entries?.length}
                        >
                          <Send size={14} className="me-1" /> Submit Week
                        </button>
                      )}
                    </div>
                  </div>

                  <table className="table table-sm align-middle mb-0">
                    <thead className="table-light">
                      <tr>
                        <th>Date</th>
                        <th>Project</th>
                        <th>Task</th>
                        <th>Time</th>
                        <th>Hours</th>
                        <th className="text-end">Action</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(activeTs.entries || []).map((en: any) => (
                        <tr key={en.id}>
                          <td className="small fw-medium">{en.work_date}</td>
                          <td className="small">{en.project_name}</td>
                          <td className="small">{en.task_description}</td>
                          <td className="small text-muted">
                            {en.start_time && en.end_time ? `${en.start_time.slice(0, 5)}–${en.end_time.slice(0, 5)}` : "Manual"}
                          </td>
                          <td className="small fw-bold">{en.hours_worked}h</td>
                          <td className="text-end">
                            {(activeTs.status === "Draft" || activeTs.status === "Rejected") && (
                              <button className="btn btn-sm btn-outline-danger" onClick={() => handleRemoveEntry(en.id)}>
                                <Trash2 size={13} />
                              </button>
                            )}
                          </td>
                        </tr>
                      ))}
                      {(!activeTs.entries || activeTs.entries.length === 0) && (
                        <tr>
                          <td colSpan={6} className="text-center py-4 text-muted small">
                            No working-hour entries logged for this week yet.
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </>
              ) : (
                <div className="text-center py-5 text-muted small">
                  Use &ldquo;Open / Load Weekly Sheet&rdquo; on the left to start entering working hours.
                </div>
              )}
            </div>

            {timesheets.length > 0 && (
              <div className="r2s-card p-3 mt-4">
                <h6 className="fw-bold mb-2">My Weekly Timesheets ({timesheets.length})</h6>
                <div className="table-responsive">
                  <table className="table table-sm align-middle mb-0">
                    <thead className="table-light">
                      <tr>
                        <th>Week</th>
                        <th>Entries</th>
                        <th>Total Hours</th>
                        <th>Status</th>
                        <th className="text-end">Select</th>
                      </tr>
                    </thead>
                    <tbody>
                      {timesheets.map((ts) => (
                        <tr key={ts.id} className={activeTs?.id === ts.id ? "table-active" : ""}>
                          <td className="small fw-medium">{ts.week_start_date} – {ts.week_end_date}</td>
                          <td className="small">{ts.entries?.length || 0}</td>
                          <td className="small fw-bold">{ts.total_hours}h</td>
                          <td><StatusBadge status={ts.status} /></td>
                          <td className="text-end">
                            <button
                              type="button"
                              className={`btn btn-sm ${activeTs?.id === ts.id ? "btn-primary" : "btn-outline-primary"} py-0 px-2`}
                              onClick={() => {
                                setSelectedTsId(ts.id);
                                setEntryForm((prev) => ({ ...prev, work_date: ts.week_start_date }));
                              }}
                            >
                              {activeTs?.id === ts.id ? "Viewing" : "Open"}
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {tab === "approvals" && (
        <div className="r2s-card p-3">
          <table className="table table-sm align-middle mb-0">
            <thead className="table-light">
              <tr>
                <th>Employee</th>
                <th>Week</th>
                <th>Entries</th>
                <th>Total Hours</th>
                <th>Billable</th>
                <th>Status</th>
                <th className="text-end">Actions</th>
              </tr>
            </thead>
            <tbody>
              {timesheets.map((ts) => (
                <tr key={ts.id}>
                  <td className="small">
                    <div className="fw-semibold">{ts.employee_name}</div>
                    <div className="text-muted" style={{ fontSize: "0.75rem" }}>{ts.employee_code}</div>
                  </td>
                  <td className="small">{ts.week_start_date} – {ts.week_end_date}</td>
                  <td className="small">{ts.entries?.length || 0}</td>
                  <td className="small fw-bold">{ts.total_hours}h</td>
                  <td className="small">{ts.billable_hours}h</td>
                  <td><StatusBadge status={ts.status} /></td>
                  <td className="text-end">
                    <div className="btn-group btn-group-sm">
                      <button
                        className="btn btn-outline-primary"
                        onClick={() => {
                          setSelectedTsId(ts.id);
                          setTab("entry");
                        }}
                      >
                        Inspect
                      </button>
                      {canManage && ts.status === "Submitted" && (
                        <>
                          <button className="btn btn-outline-success" onClick={() => handleReviewTs(ts.id, true)} title="Approve & Sync to Attendance">
                            <CheckCircle2 size={14} className="me-1" /> Approve
                          </button>
                          <button className="btn btn-outline-danger" onClick={() => handleReviewTs(ts.id, false)} title="Reject">
                            <XCircle size={14} />
                          </button>
                        </>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
              {timesheets.length === 0 && (
                <tr><td colSpan={7} className="text-center py-4 text-muted small">No timesheets submitted yet.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {tab === "modes" && (
        <div className="r2s-card p-3">
          <p className="small text-muted mb-3">
            Employees with <strong>Timesheet Mode</strong> can enter daily working hours manually. Employees with <strong>Biometric Enabled</strong> must clock via biometric hardware.
          </p>
          <table className="table table-sm align-middle mb-0">
            <thead className="table-light">
              <tr>
                <th>Employee Code</th>
                <th>Name</th>
                <th>Department</th>
                <th>Current Mode</th>
                <th className="text-end">Toggle Mode</th>
              </tr>
            </thead>
            <tbody>
              {modes.map((m) => (
                <tr key={m.id}>
                  <td className="small fw-semibold">{m.employee_code}</td>
                  <td className="small">{m.full_name}</td>
                  <td className="small text-muted">{m.department || "—"}</td>
                  <td>
                    {m.biometric_enabled ? (
                      <span className="badge bg-info-subtle text-info">Biometric Enabled</span>
                    ) : (
                      <span className="badge bg-success-subtle text-success">Timesheet Enabled (No Biometric)</span>
                    )}
                  </td>
                  <td className="text-end">
                    <button
                      className={`btn btn-sm ${m.biometric_enabled ? "btn-outline-success" : "btn-outline-secondary"}`}
                      onClick={() => toggleBiometric(m.id, m.biometric_enabled)}
                    >
                      {m.biometric_enabled ? "Switch to Timesheet" : "Enable Biometric"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
