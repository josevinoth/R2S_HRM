import React, { useEffect, useState } from "react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";

export const CompanySupportPage: React.FC = () => {
  const [tickets, setTickets] = useState<any[]>([]);
  const [form, setForm] = useState({ subject: "", category: "Technical", priority: "Medium", description: "" });

  const load = () => {
    api.get("/company/ops/support/").then((res) => setTickets(res.data.results || []));
  };

  useEffect(() => {
    load();
  }, []);

  const submitTicket = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/company/ops/support/", form);
    setForm({ subject: "", category: "Technical", priority: "Medium", description: "" });
    load();
  };

  return (
    <div>
      <h4 className="fw-bold mb-1">Help &amp; SaaS Support</h4>
      <p className="text-muted small mb-4">Submit and track support requests with R2S HRMS Cloud</p>

      <form onSubmit={submitTicket} className="r2s-card p-4 mb-4">
        <div className="row g-2 mb-2">
          <div className="col-md-6"><input className="form-control form-control-sm" placeholder="Subject *" required value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} /></div>
          <div className="col-md-3">
            <select className="form-select form-select-sm" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
              <option value="Technical">Technical</option>
              <option value="Billing">Billing</option>
              <option value="Payroll">Payroll</option>
              <option value="Access">Access</option>
            </select>
          </div>
          <div className="col-md-3">
            <select className="form-select form-select-sm" value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value })}>
              <option value="Low">Low</option>
              <option value="Medium">Medium</option>
              <option value="High">High</option>
              <option value="Critical">Critical</option>
            </select>
          </div>
        </div>
        <textarea className="form-control form-control-sm mb-2" rows={2} placeholder="Describe your issue..." required value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
        <button type="submit" className="btn btn-sm btn-primary">Create Support Ticket</button>
      </form>

      <div className="r2s-card overflow-hidden">
        <table className="table table-sm mb-0">
          <thead className="table-light"><tr><th>Ticket #</th><th>Subject</th><th>Priority</th><th>Status</th><th>Resolution</th></tr></thead>
          <tbody>
            {tickets.map((t) => (
              <tr key={t.id}>
                <td className="small fw-semibold">{t.ticket_number}</td>
                <td className="small">{t.subject}</td>
                <td className="small">{t.priority}</td>
                <td><StatusBadge status={t.status === "Resolved" || t.status === "Closed" ? "Active" : "Pending"} /></td>
                <td className="small text-muted">{t.resolution_notes || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
