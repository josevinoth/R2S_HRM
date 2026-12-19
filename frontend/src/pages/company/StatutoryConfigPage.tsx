import React, { useEffect, useState } from "react";
import api from "../../services/api";

export const StatutoryConfigPage: React.FC = () => {
  const [rules, setRules] = useState<any[]>([]);
  const [msg, setMsg] = useState("");

  const load = () => {
    api.get("/company/payroll/statutory/").then((res) => setRules(res.data.results || []));
  };

  useEffect(() => {
    load();
  }, []);

  const seedDefaults = async () => {
    const res = await api.post("/company/payroll/statutory/seed-defaults/", { financial_year: "2026-2027" });
    setMsg(`Seeded ${res.data.created_rules} statutory rules for FY ${res.data.financial_year}.`);
    load();
  };

  return (
    <div>
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h4 className="fw-bold mb-1">Indian Statutory Configuration</h4>
          <p className="text-muted small mb-0">Effective-date and state-specific rules for PF, ESI, PT, TDS, LWF, Gratuity, and Bonus (database-driven)</p>
        </div>
        <button onClick={seedDefaults} className="btn btn-primary btn-sm">
          Seed Standard Indian FY 2026-27 Rules
        </button>
      </div>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}

      <div className="row g-3">
        {rules.map((r) => (
          <div className="col-md-6" key={r.id}>
            <div className="r2s-card p-3 h-100">
              <div className="d-flex justify-content-between align-items-center mb-2">
                <span className="fw-bold text-primary">{r.statutory_type} — {r.state || "ALL"}</span>
                <span className="badge bg-light text-dark border">FY {r.financial_year} · From {r.effective_from}</span>
              </div>
              <pre className="bg-light p-2 rounded small mb-0" style={{ maxHeight: 170, overflow: "auto", fontSize: "0.75rem" }}>
                {JSON.stringify(r.config_data, null, 2)}
              </pre>
            </div>
          </div>
        ))}
        {rules.length === 0 && (
          <div className="col-12">
            <div className="r2s-card p-4 text-muted small">
              No statutory rules configured yet. Click &ldquo;Seed Standard Indian FY 2026-27 Rules&rdquo; above to initialize PF, ESI, PT, TDS, LWF, Gratuity, and Bonus rules in PostgreSQL.
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
