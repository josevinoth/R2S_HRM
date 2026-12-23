import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, IndianRupee, Plus, XCircle } from "lucide-react";
import api from "../../services/api";
import { useAuth } from "../../contexts/AuthContext";
import { StatusBadge } from "../../components/StatusBadge";

export const LoansAdvancesPage: React.FC<{ mode?: "admin" | "ess" }> = ({ mode = "admin" }) => {
  const { hasPermission } = useAuth();
  const isEssMode = mode === "ess";
  const canViewAll = !isEssMode && hasPermission("view_payroll");
  const canApprove = !isEssMode && hasPermission("approve_payroll");

  const [loans, setLoans] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [selectedLoan, setSelectedLoan] = useState<any | null>(null);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const [form, setForm] = useState({
    employee: "",
    loan_type: "Salary Advance",
    principal_amount: "20000.00",
    tenure_months: "4",
    monthly_emi: "5000.00",
    start_deduction_date: new Date().toISOString().slice(0, 10),
    reason: "",
  });

  const loadData = useCallback(async () => {
    try {
      const loanRes = await api.get("/company/payroll/loans/");
      setLoans(loanRes.data.results || []);
      if (canViewAll) {
        const empRes = await api.get("/company/hr/employees/");
        setEmployees(empRes.data.results || []);
      }
    } catch {
      setErr("Failed to load employee loans & advances.");
    }
  }, [canViewAll]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const recalcEmi = (principal: string, tenure: string) => {
    const p = parseFloat(principal);
    const t = parseInt(tenure, 10);
    if (p > 0 && t > 0) return (p / t).toFixed(2);
    return "";
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      await api.post("/company/payroll/loans/", {
        ...form,
        employee: form.employee ? Number(form.employee) : undefined,
        tenure_months: Number(form.tenure_months),
      });
      setMsg("Loan / advance request created.");
      setForm({ ...form, reason: "" });
      await loadData();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to create loan request.");
    }
  };

  const handleAction = async (id: number, action: "approve" | "reject") => {
    setMsg("");
    setErr("");
    try {
      await api.post(`/company/payroll/loans/${id}/${action}/`, {});
      setMsg(action === "approve" ? "Loan approved and scheduled for monthly payroll EMI recovery." : "Loan request rejected.");
      await loadData();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || `Failed to ${action} loan.`);
    }
  };

  return (
    <div>
      <div className="mb-4">
        <h4 className="fw-bold mb-1">{isEssMode ? "My Loans & Salary Advances" : "Loans & Salary Advances (Payroll Admin)"}</h4>
        <p className="text-muted small mb-0">
          {isEssMode
            ? "Request salary advances and track your monthly EMI repayment schedule"
            : "Manage employee salary advances and loans with automatic monthly EMI deductions in Payroll Runs"}
        </p>
      </div>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      <div className="row g-4">
        <div className="col-lg-4">
          <form onSubmit={handleSubmit} className="r2s-card p-3">
            <h6 className="fw-bold mb-3 d-flex align-items-center gap-2">
              <IndianRupee size={16} /> Request Loan / Advance
            </h6>
            <div className="row g-2">
              {canViewAll && (
                <div className="col-12">
                  <label className="form-label small mb-1">Employee</label>
                  <select className="form-select form-select-sm" value={form.employee} onChange={(e) => setForm({ ...form, employee: e.target.value })}>
                    <option value="">My Profile / Select Employee</option>
                    {employees.map((emp) => (
                      <option key={emp.id} value={emp.id}>{emp.employee_code} - {emp.full_name}</option>
                    ))}
                  </select>
                </div>
              )}
              <div className="col-12">
                <label className="form-label small mb-1">Loan Type</label>
                <select className="form-select form-select-sm" value={form.loan_type} onChange={(e) => setForm({ ...form, loan_type: e.target.value })}>
                  <option value="Salary Advance">Salary Advance</option>
                  <option value="Personal Loan">Personal Loan</option>
                  <option value="Emergency Loan">Emergency Loan</option>
                  <option value="Festival Advance">Festival Advance</option>
                </select>
              </div>
              <div className="col-6">
                <label className="form-label small mb-1">Principal (₹)</label>
                <input
                  type="number"
                  step="100"
                  min="500"
                  required
                  className="form-control form-control-sm"
                  value={form.principal_amount}
                  onChange={(e) => {
                    const emi = recalcEmi(e.target.value, form.tenure_months);
                    setForm({ ...form, principal_amount: e.target.value, monthly_emi: emi || form.monthly_emi });
                  }}
                />
              </div>
              <div className="col-6">
                <label className="form-label small mb-1">Tenure (Months)</label>
                <input
                  type="number"
                  min="1"
                  max="60"
                  required
                  className="form-control form-control-sm"
                  value={form.tenure_months}
                  onChange={(e) => {
                    const emi = recalcEmi(form.principal_amount, e.target.value);
                    setForm({ ...form, tenure_months: e.target.value, monthly_emi: emi || form.monthly_emi });
                  }}
                />
              </div>
              <div className="col-6">
                <label className="form-label small mb-1">Monthly EMI (₹)</label>
                <input
                  type="number"
                  step="0.01"
                  min="1"
                  required
                  className="form-control form-control-sm"
                  value={form.monthly_emi}
                  onChange={(e) => setForm({ ...form, monthly_emi: e.target.value })}
                />
              </div>
              <div className="col-6">
                <label className="form-label small mb-1">Start Deduction</label>
                <input
                  type="date"
                  required
                  className="form-control form-control-sm"
                  value={form.start_deduction_date}
                  onChange={(e) => setForm({ ...form, start_deduction_date: e.target.value })}
                />
              </div>
              <div className="col-12">
                <textarea className="form-control form-control-sm" rows={2} placeholder="Reason / Notes" value={form.reason} onChange={(e) => setForm({ ...form, reason: e.target.value })} />
              </div>
              <div className="col-12">
                <button type="submit" className="btn btn-sm btn-primary w-100">
                  <Plus size={15} className="me-1" /> Submit Loan Request
                </button>
              </div>
            </div>
          </form>
        </div>

        <div className="col-lg-8">
          <div className="r2s-card p-3 mb-4">
            <table className="table table-sm align-middle mb-0">
              <thead className="table-light">
                <tr>
                  <th>Loan #</th>
                  <th>Employee</th>
                  <th>Principal</th>
                  <th>EMI / mo</th>
                  <th>Outstanding</th>
                  <th>Status</th>
                  <th className="text-end">Actions</th>
                </tr>
              </thead>
              <tbody>
                {loans.map((ln) => (
                  <tr key={ln.id}>
                    <td className="small font-monospace fw-semibold">{ln.loan_number}</td>
                    <td className="small">
                      <div>{ln.employee_name}</div>
                      <div className="text-muted" style={{ fontSize: "0.75rem" }}>{ln.loan_type}</div>
                    </td>
                    <td className="small">₹{ln.principal_amount}</td>
                    <td className="small">₹{ln.monthly_emi}</td>
                    <td className="small fw-bold">₹{ln.outstanding_balance}</td>
                    <td><StatusBadge status={ln.status} /></td>
                    <td className="text-end">
                      <div className="btn-group btn-group-sm">
                        <button className="btn btn-outline-primary" onClick={() => setSelectedLoan(ln)}>
                          Schedule
                        </button>
                        {canApprove && ln.status === "Pending" && (
                          <>
                            <button className="btn btn-outline-success" onClick={() => handleAction(ln.id, "approve")} title="Approve">
                              <CheckCircle2 size={14} />
                            </button>
                            <button className="btn btn-outline-danger" onClick={() => handleAction(ln.id, "reject")} title="Reject">
                              <XCircle size={14} />
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
                {loans.length === 0 && (
                  <tr><td colSpan={7} className="text-center py-4 text-muted small">No employee loans or advances recorded.</td></tr>
                )}
              </tbody>
            </table>
          </div>

          {selectedLoan && (
            <div className="r2s-card p-3">
              <div className="d-flex justify-content-between align-items-center mb-2">
                <h6 className="fw-bold mb-0">Repayment Ledger — {selectedLoan.loan_number}</h6>
                <button className="btn btn-sm btn-outline-secondary" onClick={() => setSelectedLoan(null)}>Close</button>
              </div>
              <table className="table table-sm mb-0">
                <thead className="table-light">
                  <tr><th>Period</th><th>Date</th><th>Source</th><th>Recovered</th></tr>
                </thead>
                <tbody>
                  {(selectedLoan.repayments || []).map((rep: any) => (
                    <tr key={rep.id}>
                      <td className="small">{rep.month}/{rep.year}</td>
                      <td className="small">{rep.payment_date}</td>
                      <td className="small">{rep.source}</td>
                      <td className="small fw-semibold">₹{rep.amount}</td>
                    </tr>
                  ))}
                  {(!selectedLoan.repayments || selectedLoan.repayments.length === 0) && (
                    <tr><td colSpan={4} className="text-center py-3 text-muted small">No payroll EMI deductions processed yet.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
