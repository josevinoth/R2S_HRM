import React, { useCallback, useEffect, useState } from "react";
import api from "../../services/api";
import { useAuth } from "../../contexts/AuthContext";
import { StatusBadge } from "../../components/StatusBadge";

export const ExpensesPage: React.FC<{ mode?: "admin" | "ess" }> = ({ mode = "admin" }) => {
  const { hasPermission } = useAuth();
  const isEssMode = mode === "ess";
  const canApprove = !isEssMode && hasPermission("approve_payroll");
  const canPickEmployee = !isEssMode && (hasPermission("approve_payroll") || hasPermission("view_employee"));

  const [claims, setClaims] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [form, setForm] = useState({
    employee: "",
    title: "",
    category: "Travel",
    expense_date: new Date().toISOString().slice(0, 10),
    amount: "",
    description: "",
  });

  const load = useCallback(() => {
    api.get("/company/ops/expenses/").then((res) => setClaims(res.data.results || []));
    if (canPickEmployee) {
      api.get("/company/hr/employees/").then((res) => {
        const list = res.data.results || [];
        setEmployees(list);
        if (list.length && !form.employee) setForm((f) => ({ ...f, employee: String(list[0].id) }));
      });
    }
  }, [canPickEmployee]);

  useEffect(() => {
    load();
  }, [load]);

  const submitClaim = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      const payload: any = { ...form };
      if (canPickEmployee && form.employee) payload.employee = Number(form.employee);
      else delete payload.employee;
      await api.post("/company/ops/expenses/", payload);
      setMsg("Expense claim submitted.");
      setForm({ ...form, title: "", amount: "", description: "" });
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to submit expense claim.");
    }
  };

  const reviewClaim = async (id: number, decision: "Approved" | "Rejected" | "Reimbursed") => {
    await api.post(`/company/ops/expenses/${id}/review/`, { decision });
    load();
  };

  return (
    <div>
      <h4 className="fw-bold mb-1">{isEssMode ? "My Expense Claims" : "Expenses & Reimbursements (HR / Finance)"}</h4>
      <p className="text-muted small mb-4">
        {isEssMode
          ? "Submit reimbursement claims and track approval status"
          : "Review company expense claims, approve payouts, and mark reimbursements"}
      </p>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      <form onSubmit={submitClaim} className="r2s-card p-4 mb-4">
        <div className="row g-2">
          {canPickEmployee && (
            <div className="col-md-3">
              <select className="form-select form-select-sm" value={form.employee} onChange={(e) => setForm({ ...form, employee: e.target.value })}>
                {employees.map((e) => <option key={e.id} value={e.id}>{e.full_name}</option>)}
              </select>
            </div>
          )}
          <div className={canPickEmployee ? "col-md-3" : "col-md-4"}><input className="form-control form-control-sm" placeholder="Expense Title *" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></div>
          <div className="col-md-2">
            <select className="form-select form-select-sm" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
              <option value="Travel">Travel</option>
              <option value="Meals">Meals</option>
              <option value="Accommodation">Accommodation</option>
              <option value="Internet">Internet</option>
              <option value="Equipment">Equipment</option>
            </select>
          </div>
          <div className="col-md-2"><input type="date" className="form-control form-control-sm" value={form.expense_date} onChange={(e) => setForm({ ...form, expense_date: e.target.value })} /></div>
          <div className="col-md-2"><input type="number" step="0.01" className="form-control form-control-sm" placeholder="Amount ₹ *" required value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} /></div>
        </div>
        <button type="submit" disabled={canPickEmployee && !employees.length} className="btn btn-sm btn-primary mt-3">Submit Expense Claim</button>
      </form>

      <div className="r2s-card overflow-hidden">
        <table className="table table-sm table-hover align-middle mb-0">
          <thead className="table-light">
            <tr>{!isEssMode && <th>Employee</th>}<th>Title</th><th>Category</th><th>Date</th><th>Amount</th><th>Status</th>{canApprove && <th className="text-end">Action</th>}</tr>
          </thead>
          <tbody>
            {claims.map((c) => (
              <tr key={c.id}>
                {!isEssMode && <td className="small fw-medium">{c.employee_name}</td>}
                <td className="small">{c.title}</td>
                <td className="small">{c.category}</td>
                <td className="small">{c.expense_date}</td>
                <td className="small fw-bold">₹{c.amount}</td>
                <td><StatusBadge status={c.status === "Approved" || c.status === "Reimbursed" ? "Active" : c.status === "Rejected" ? "Suspended" : "Pending"} /></td>
                {canApprove && (
                  <td className="text-end">
                    {c.status === "Pending" && (
                      <div className="btn-group btn-group-sm">
                        <button onClick={() => reviewClaim(c.id, "Approved")} className="btn btn-outline-success">Approve</button>
                        <button onClick={() => reviewClaim(c.id, "Rejected")} className="btn btn-outline-danger">Reject</button>
                      </div>
                    )}
                    {c.status === "Approved" && (
                      <button onClick={() => reviewClaim(c.id, "Reimbursed")} className="btn btn-sm btn-outline-primary">Mark Reimbursed</button>
                    )}
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
