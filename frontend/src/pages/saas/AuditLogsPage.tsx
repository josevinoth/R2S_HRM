import React, { useEffect, useState } from "react";
import api from "../../services/api";
import { AuditLogEntry } from "../../types";
import { StatusBadge } from "../../components/StatusBadge";

export const AuditLogsPage: React.FC = () => {
  const [logs, setLogs] = useState<AuditLogEntry[]>([]);
  const [search, setSearch] = useState("");

  useEffect(() => {
    api.get("/saas/audit-logs/", { params: { search: search || undefined } }).then((res) => setLogs(res.data.results || []));
  }, [search]);

  return (
    <div>
      <h4 className="fw-bold mb-1">Platform Audit Logs</h4>
      <p className="text-muted small mb-4">Immutable security and administrative event trail</p>
      <div className="r2s-card p-3 mb-3">
        <input
          className="form-control"
          placeholder="Filter by action, module, or user email..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>
      <div className="r2s-card overflow-hidden">
        <div className="table-responsive">
          <table className="table table-sm table-hover align-middle mb-0">
            <thead className="table-light">
              <tr><th>Time</th><th>Action</th><th>Module</th><th>Tenant</th><th>User</th><th>IP</th><th>Status</th></tr>
            </thead>
            <tbody>
              {logs.map((l) => (
                <tr key={l.id}>
                  <td className="small text-muted">{new Date(l.timestamp).toLocaleString()}</td>
                  <td className="small fw-medium">{l.action}</td>
                  <td className="small">{l.module}</td>
                  <td className="small">{l.tenant_code}</td>
                  <td className="small">{l.user_email}</td>
                  <td className="small text-muted">{l.ip_address || "—"}</td>
                  <td><StatusBadge status={l.success ? "Active" : "Suspended"} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
