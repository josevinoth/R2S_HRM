import React, { useEffect, useState } from "react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";

export const CompanySubscriptionPage: React.FC = () => {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    api.get("/company/subscription/").then((res) => setData(res.data));
  }, []);

  if (!data) return <div className="text-center py-5"><div className="spinner-border text-primary" /></div>;

  const sub = data.subscription;

  return (
    <div>
      <h4 className="fw-bold mb-1">Subscription &amp; Entitlements</h4>
      <p className="text-muted small mb-4">Your active plan, employee capacity, and billing history</p>

      {sub ? (
        <div className="r2s-card p-4 mb-4">
          <div className="d-flex justify-content-between align-items-center mb-3">
            <div>
              <h5 className="fw-bold mb-0">{sub.plan_name}</h5>
              <small className="text-muted">{sub.billing_cycle} Billing</small>
            </div>
            <StatusBadge status={sub.subscription_status} />
          </div>
          <div className="row g-3 small mb-3">
            <div className="col-md-3"><strong>Billable Employees:</strong> {data.billable_employee_count} / {data.employee_limit}</div>
            <div className="col-md-3"><strong>Monthly Amount:</strong> ₹{sub.monthly_amount}</div>
            <div className="col-md-3"><strong>Annual Amount:</strong> ₹{sub.annual_amount}</div>
            <div className="col-md-3"><strong>Renewal Date:</strong> {sub.renewal_date || sub.end_date}</div>
          </div>
          <div className="d-flex flex-wrap gap-2">
            {(sub.enabled_modules || []).map((m: string) => (
              <span key={m} className="badge bg-primary-subtle text-primary px-3 py-2">{m}</span>
            ))}
          </div>
        </div>
      ) : (
        <div className="alert alert-warning">No active subscription found.</div>
      )}

      <div className="r2s-card p-4">
        <h6 className="fw-bold mb-3">Invoices</h6>
        <table className="table table-sm mb-0">
          <thead className="table-light">
            <tr><th>Invoice #</th><th>Total</th><th>Due Date</th><th>Status</th></tr>
          </thead>
          <tbody>
            {(data.invoices || []).map((inv: any) => (
              <tr key={inv.id}>
                <td className="small fw-semibold">{inv.invoice_number}</td>
                <td className="small">₹{inv.total_amount}</td>
                <td className="small">{inv.due_date}</td>
                <td><StatusBadge status={inv.status} /></td>
              </tr>
            ))}
            {(!data.invoices || data.invoices.length === 0) && (
              <tr><td colSpan={4} className="text-center text-muted small py-3">No invoices yet.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
