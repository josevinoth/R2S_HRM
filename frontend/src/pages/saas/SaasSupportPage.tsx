import React, { useEffect, useState } from "react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";

export const SaasSupportPage: React.FC = () => {
  const [tickets, setTickets] = useState<any[]>([]);
  const [notes, setNotes] = useState<Record<number, string>>({});

  const load = () => {
    api.get("/saas/support/").then((res) => setTickets(res.data.results || []));
  };

  useEffect(() => {
    load();
  }, []);

  const resolveTicket = async (id: number) => {
    await api.post(`/saas/support/${id}/resolve/`, {
      status: "Resolved",
      resolution_notes: notes[id] || "Resolved by SaaS Support",
    });
    load();
  };

  return (
    <div>
      <h4 className="fw-bold mb-1">Support Management</h4>
      <p className="text-muted small mb-4">Customer support tickets across all SaaS tenants</p>

      <div className="r2s-card overflow-hidden">
        <table className="table table-sm align-middle mb-0">
          <thead className="table-light">
            <tr><th>Ticket #</th><th>Company</th><th>Subject</th><th>Priority</th><th>Status</th><th>Resolution</th></tr>
          </thead>
          <tbody>
            {tickets.map((t) => (
              <tr key={t.id}>
                <td className="small fw-semibold">{t.ticket_number}</td>
                <td className="small">{t.company_name} ({t.tenant_code})</td>
                <td className="small">{t.subject}<div className="text-muted" style={{ fontSize: "0.72rem" }}>{t.description}</div></td>
                <td className="small">{t.priority}</td>
                <td><StatusBadge status={t.status === "Resolved" || t.status === "Closed" ? "Active" : "Pending"} /></td>
                <td style={{ minWidth: 240 }}>
                  {t.status !== "Resolved" ? (
                    <div className="input-group input-group-sm">
                      <input
                        className="form-control"
                        placeholder="Resolution note..."
                        value={notes[t.id] || ""}
                        onChange={(e) => setNotes({ ...notes, [t.id]: e.target.value })}
                      />
                      <button onClick={() => resolveTicket(t.id)} className="btn btn-success">Resolve</button>
                    </div>
                  ) : (
                    <span className="small text-muted">{t.resolution_notes}</span>
                  )}
                </td>
              </tr>
            ))}
            {tickets.length === 0 && <tr><td colSpan={6} className="text-center text-muted small py-4">No support tickets raised yet.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
};
