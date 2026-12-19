import React, { useEffect, useState } from "react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";

export const SystemHealthPage: React.FC = () => {
  const [health, setHealth] = useState<any>(null);

  useEffect(() => {
    api.get("/saas/system-health/").then((res) => setHealth(res.data.data));
  }, []);

  if (!health) return <div className="text-center py-5"><div className="spinner-border text-primary" /></div>;

  return (
    <div>
      <h4 className="fw-bold mb-1">System Health</h4>
      <p className="text-muted small mb-4">Real-time database and session diagnostics</p>
      <div className="r2s-card p-4">
        <div className="row g-3 small">
          <div className="col-md-4"><strong>Database:</strong> <StatusBadge status={health.database_connected ? "Active" : "Suspended"} /> ({health.database_vendor})</div>
          <div className="col-md-4"><strong>Active Sessions:</strong> {health.active_sessions}</div>
          <div className="col-md-4"><strong>Total Tenants:</strong> {health.total_tenants}</div>
          <div className="col-md-4"><strong>Total Users:</strong> {health.total_users}</div>
          <div className="col-md-8"><strong>Server Time:</strong> {new Date(health.server_time).toLocaleString()}</div>
        </div>
      </div>
    </div>
  );
};
