import React, { useEffect, useState } from "react";
import api from "../../services/api";
import { SubscriptionSummary } from "../../types";
import { StatusBadge } from "../../components/StatusBadge";

export const SubscriptionsPage: React.FC = () => {
  const [subs, setSubs] = useState<SubscriptionSummary[]>([]);
  const [msg, setMsg] = useState("");

  const load = () => {
    api.get("/saas/subscriptions/").then((res) => setSubs(res.data.results || []));
  };

  useEffect(() => {
    load();
  }, []);

  const handleGenerateInvoice = async (id: number) => {
    const res = await api.post(`/saas/subscriptions/${id}/generate-invoice/`);
    setMsg(`Invoice ${res.data.invoice.invoice_number} generated.`);
  };

  return (
    <div>
      <h4 className="fw-bold mb-1">Subscriptions</h4>
      <p className="text-muted small mb-4">Active, trial, and expiring customer subscriptions</p>
      {msg && <div className="alert alert-success py-2 small">{msg}</div>}

      <div className="r2s-card overflow-hidden">
        <div className="table-responsive">
          <table className="table table-hover align-middle mb-0">
            <thead className="table-light">
              <tr>
                <th>Company</th>
                <th>Plan</th>
                <th>Cycle</th>
                <th>Employees</th>
                <th>Monthly / Annual</th>
                <th>End Date</th>
                <th>Status</th>
                <th className="text-end">Invoice</th>
              </tr>
            </thead>
            <tbody>
              {subs.map((s) => (
                <tr key={s.id}>
                  <td>
                    <div className="fw-semibold small">{s.company_name}</div>
                    <div className="text-muted" style={{ fontSize: "0.75rem" }}>{s.tenant_code}</div>
                  </td>
                  <td className="small">{s.plan_name}</td>
                  <td className="small">{s.billing_cycle}</td>
                  <td className="small">{s.billing_employee_count}</td>
                  <td className="small">₹{s.monthly_amount} / ₹{s.annual_amount}</td>
                  <td className="small">{s.end_date}</td>
                  <td><StatusBadge status={s.subscription_status} /></td>
                  <td className="text-end">
                    <button
                      onClick={() => handleGenerateInvoice(s.id)}
                      className="btn btn-sm btn-outline-primary"
                    >
                      Generate Invoice
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
