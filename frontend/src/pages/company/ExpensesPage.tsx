import React, { useEffect, useState } from "react";
import api from "../../services/api";
import { useAuth } from "../../contexts/AuthContext";
import { StatusBadge } from "../../components/StatusBadge";

export const ExpensesPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const [claims, setClaims] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [form, setForm] = useState({
    employee: "",
    title: "",
    category: "Travel",
    expense_date: new Date().toISOString().slice(0, 10),
    amount: "",
    description: "",
  });

  const canApprove = hasPermission("approve_payroll");

  const load = () => {
    api.get("/company/ops/expenses/").then((res) => setClaims(res.data.results || []));
    api.get("/company/hr/employees/").then((res) => {
      const list = res.data.results || [];
      setEmployees(list);
      if (list.length && !form.employee) setForm((f) => ({ ...f, employee: String(list[0].id) }));
    });
  };

  useEffect(() => {
    load();
  }, []);

  const submitClaim = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/company/ops/expenses/", { ...form, employee: Number(form.employee) });
    setForm({ ...form, title: "", amount: "", description: "" });
    load();
  };

  const reviewClaim = async (id: number, decision: "Approved" | "Rejected" | "Reimbursed") => {
    await api.post(`/company/ops/expenses/${id}/review/`, { decision });
    load();
  };

  return (
    <div>
      <h4 className="fw-bold mb-1">Expenses &amp; Reimbursements</h4>
      <p className="text-muted small mb-4">Submit claims and approve employee reimbursements</p>

      <form onSubmit={submitClaim} className="r2s-card p-4 mb-4">
        <div className="row g-2">
          <div className="col-md-3">
            <select className="form-select form-select-sm" value={form.employee} onChange={(e) => setForm({ ...form, employee: e.target.value })}>
              {employees.map((e) => <option key={e.id} value={e.id}>{e.full_name}</option>)}
            </select>
          </div>
          <div className="col-md-3"><input className="form-control form-control-sm" placeholder="Expense Title *" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></div>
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
        <button type="submit" disabled={!employees.length} className="btn btn-sm btn-primary mt-3">Submit Expense Claim</button>
      </form>

      <div className="r2s-card overflow-hidden">
        <table className="table table-sm table-hover align-middle mb-0">
          <thead className="table-light">
            <tr><th>Employee</th><th>Title</th><th>Category</th><th>Date</th><th>Amount</th><th>Status</th><th className="text-end">Action</th></tr>
          </thead>
          <tbody>
            {claims.map((c) => (
              <tr key={c.id}>
                <td className="small fw-medium">{c.employee_name}</td>
                <td className="small">{c.title}</td>
                <td className="small">{c.category}</td>
                <td className="small">{c.expense_date}</td>
                <td className="small fw-bold">₹{c.amount}</td>
                <td><StatusBadge status={c.status === "Approved" || c.status === "Reimbursed" ? "Active" : c.status === "Rejected" ? "Suspended" : "Pending"} /></td>
                <td className="text-end">
                  {canApprove && c.status === "Pending" && (
                    <div className="btn-group btn-group-sm">
                      <button onClick={() => reviewClaim(c.id, "Approved")} className="btn btn-outline-success">Approve</button>
                      <button onClick={() => reviewClaim(c.id, "Rejected")} className="btn btn-outline-danger">Reject</button>
                    </div>
                  )}
                  {canApprove && c.status === "Approved" && (
                    <button onClick={() => reviewClaim(c.id, "Reimbursed")} className="btn btn-sm btn-outline-primary">Mark Reimbursed</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
