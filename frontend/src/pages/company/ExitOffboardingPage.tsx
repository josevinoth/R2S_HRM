import React, { useCallback, useEffect, useState } from "react";
import api from "../../services/api";
import { useAuth } from "../../contexts/AuthContext";
import { StatusBadge } from "../../components/StatusBadge";

export const ExitOffboardingPage: React.FC<{ mode?: "admin" | "ess" }> = ({ mode = "admin" }) => {
  const { hasPermission } = useAuth();
  const isEssMode = mode === "ess";
  const canManageExit = !isEssMode && (hasPermission("edit_employee") || hasPermission("approve_payroll"));
  const canSettle = !isEssMode && hasPermission("approve_payroll");

  const [exits, setExits] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [form, setForm] = useState({
    employee: "",
    resignation_date: new Date().toISOString().slice(0, 10),
    last_working_day: new Date().toISOString().slice(0, 10),
    notice_period_days: 30,
    reason: "",
  });

  const load = useCallback(() => {
    api.get("/company/enterprise/exits/").then((res) => setExits(res.data.results || []));
    if (canManageExit) {
      api.get("/company/hr/employees/").then((res) => {
        const list = res.data.results || [];
        setEmployees(list);
        if (list.length && !form.employee) setForm((f) => ({ ...f, employee: String(list[0].id) }));
      });
    }
  }, [canManageExit]);

  useEffect(() => {
    load();
  }, [load]);

  const submitExit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    setMsg("");
    try {
      const payload: any = { ...form };
      if (canManageExit && form.employee) payload.employee = Number(form.employee);
      else delete payload.employee;
      await api.post("/company/enterprise/exits/", payload);
      setMsg("Resignation submitted; employee moved to Notice Period.");
      setForm({ ...form, reason: "" });
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to submit exit request.");
    }
  };

  const settleExit = async (id: number) => {
    setErr("");
    setMsg("");
    try {
      const res = await api.post(`/company/enterprise/exits/${id}/settle/`, {
        gratuity_amount: "0.00",
        deductions_amount: "0.00",
        settlement_remarks: "Full & Final settled",
      });
      setMsg(`F&F Settled! Net Payable: ₹${res.data.data.fnf_net_payable}`);
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Settlement failed.");
    }
  };

  return (
    <div>
      <h4 className="fw-bold mb-1">
        {isEssMode ? "My Resignation & Exit Status" : "Exit & Full & Final (F&F) Offboarding"}
      </h4>
      <p className="text-muted small mb-4">
        {isEssMode
          ? "Submit your resignation and track notice period, clearance, and settlement status"
          : "Manage resignations, notice periods, asset clearance checks, and F&F settlements"}
      </p>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      <form onSubmit={submitExit} className="r2s-card p-4 mb-4">
        <div className="row g-2">
          {canManageExit && (
            <div className="col-md-3">
              <label className="form-label small fw-medium">Employee</label>
              <select className="form-select form-select-sm" value={form.employee} onChange={(e) => setForm({ ...form, employee: e.target.value })}>
                {employees.map((e) => <option key={e.id} value={e.id}>{e.full_name}</option>)}
              </select>
            </div>
          )}
          <div className="col-md-2">
            <label className="form-label small fw-medium">Resignation Date</label>
            <input type="date" className="form-control form-control-sm" value={form.resignation_date} onChange={(e) => setForm({ ...form, resignation_date: e.target.value })} />
          </div>
          <div className="col-md-2">
            <label className="form-label small fw-medium">Last Working Day</label>
            <input type="date" className="form-control form-control-sm" value={form.last_working_day} onChange={(e) => setForm({ ...form, last_working_day: e.target.value })} />
          </div>
          <div className={canManageExit ? "col-md-3" : "col-md-6"}>
            <label className="form-label small fw-medium">Reason *</label>
            <input className="form-control form-control-sm" required value={form.reason} onChange={(e) => setForm({ ...form, reason: e.target.value })} />
          </div>
          <div className="col-md-2 d-flex align-items-end">
            <button type="submit" disabled={canManageExit && !employees.length} className="btn btn-sm btn-primary w-100">Submit Exit</button>
          </div>
        </div>
      </form>

      <div className="r2s-card overflow-hidden">
        <table className="table table-sm align-middle mb-0">
          <thead className="table-light">
            <tr>{!isEssMode && <th>Employee</th>}<th>Resigned</th><th>LWD</th><th>Leave Encashment</th><th>F&amp;F Net</th><th>Status</th>{canSettle && <th className="text-end">Action</th>}</tr>
          </thead>
          <tbody>
            {exits.map((ex) => (
              <tr key={ex.id}>
                {!isEssMode && <td className="small fw-medium">{ex.employee_name} ({ex.employee_code})</td>}
                <td className="small">{ex.resignation_date}</td>
                <td className="small">{ex.last_working_day}</td>
                <td className="small">₹{ex.leave_encashment_amount}</td>
                <td className="small fw-bold text-success">₹{ex.fnf_net_payable}</td>
                <td><StatusBadge status={ex.status === "Settled" ? "Active" : "Pending"} /></td>
                {canSettle && (
                  <td className="text-end">
                    {ex.status !== "Settled" && (
                      <button onClick={() => settleExit(ex.id)} className="btn btn-sm btn-success">Approve &amp; Settle F&amp;F</button>
                    )}
                  </td>
                )}
              </tr>
            ))}
            {exits.length === 0 && (
              <tr><td colSpan={canSettle ? 7 : 5} className="text-center text-muted small py-3">No exit records found.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
