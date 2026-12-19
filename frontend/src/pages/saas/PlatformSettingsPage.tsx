import React, { useEffect, useState } from "react";
import api from "../../services/api";

export const PlatformSettingsPage: React.FC = () => {
  const [cfg, setCfg] = useState<any>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api.get("/saas/platform-settings/").then((res) => setCfg(res.data.data));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaved(false);
    const res = await api.patch("/saas/platform-settings/", cfg);
    setCfg(res.data.data);
    setSaved(true);
  };

  if (!cfg) return <div className="text-center py-5"><div className="spinner-border text-primary" /></div>;

  return (
    <div style={{ maxWidth: 720 }}>
      <h4 className="fw-bold mb-1">Platform Settings</h4>
      <p className="text-muted small mb-4">Global SaaS configuration and security thresholds</p>
      {saved && <div className="alert alert-success py-2 small">Settings updated.</div>}
      <form onSubmit={handleSave} className="r2s-card p-4">
        <div className="row g-3">
          <div className="col-md-6">
            <label className="form-label small fw-medium">Platform Name</label>
            <input className="form-control" value={cfg.platform_name} onChange={(e) => setCfg({ ...cfg, platform_name: e.target.value })} />
          </div>
          <div className="col-md-6">
            <label className="form-label small fw-medium">Support Email</label>
            <input className="form-control" value={cfg.support_email} onChange={(e) => setCfg({ ...cfg, support_email: e.target.value })} />
          </div>
          <div className="col-md-4">
            <label className="form-label small fw-medium">Default Currency</label>
            <input className="form-control" value={cfg.default_currency} onChange={(e) => setCfg({ ...cfg, default_currency: e.target.value })} />
          </div>
          <div className="col-md-4">
            <label className="form-label small fw-medium">Max Failed Logins</label>
            <input type="number" className="form-control" value={cfg.max_failed_login_attempts} onChange={(e) => setCfg({ ...cfg, max_failed_login_attempts: Number(e.target.value) })} />
          </div>
          <div className="col-md-4">
            <label className="form-label small fw-medium">Lockout (Minutes)</label>
            <input type="number" className="form-control" value={cfg.lockout_minutes} onChange={(e) => setCfg({ ...cfg, lockout_minutes: Number(e.target.value) })} />
          </div>
        </div>
        <button type="submit" className="btn btn-primary mt-4">Save Configuration</button>
      </form>
    </div>
  );
};
