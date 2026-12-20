import React, { useEffect, useState } from "react";
import { CheckCircle2, Lock, Printer } from "lucide-react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";
import { TaxInvoiceModal } from "../../components/TaxInvoiceModal";

const MODULE_GROUPS = [
  { group: "Core & Time", modules: ["CORE_HR", "ATTENDANCE", "LEAVE", "DOCUMENTS"] },
  { group: "Payroll & Finance", modules: ["PAYROLL", "EXPENSES"] },
  { group: "Talent & Enterprise", modules: ["RECRUITMENT", "PERFORMANCE", "ASSETS", "OFFBOARDING", "LEARNING", "REPORTS"] },
];

export const CompanySubscriptionPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [selectedInv, setSelectedInv] = useState<any | null>(null);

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
          <div className="row g-3">
            {MODULE_GROUPS.map((grp) => (
              <div className="col-md-4" key={grp.group}>
                <div className="border rounded-3 p-3 bg-light h-100">
                  <div className="small fw-bold text-primary mb-2">{grp.group}</div>
                  {grp.modules.map((m) => {
                    const enabled = (sub.enabled_modules || []).includes(m);
                    return (
                      <div key={m} className="d-flex justify-content-between align-items-center small py-1">
                        <span className={enabled ? "fw-medium" : "text-muted"}>{m}</span>
                        {enabled ? (
                          <span className="text-success d-inline-flex align-items-center gap-1">
                            <CheckCircle2 size={14} /> Enabled
                          </span>
                        ) : (
                          <span className="text-muted d-inline-flex align-items-center gap-1">
                            <Lock size={13} /> Upgrade
                          </span>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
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
            <tr><th>Invoice #</th><th>Total</th><th>Due Date</th><th>Status</th><th className="text-end">Receipt</th></tr>
          </thead>
          <tbody>
            {(data.invoices || []).map((inv: any) => (
              <tr key={inv.id}>
                <td className="small fw-semibold">{inv.invoice_number}</td>
                <td className="small">₹{inv.total_amount}</td>
                <td className="small">{inv.due_date}</td>
                <td><StatusBadge status={inv.status} /></td>
                <td className="text-end">
                  <button className="btn btn-sm btn-outline-primary" onClick={() => setSelectedInv(inv)}>
                    <Printer size={14} className="me-1" /> Tax Invoice
                  </button>
                </td>
              </tr>
            ))}
            {(!data.invoices || data.invoices.length === 0) && (
              <tr><td colSpan={5} className="text-center text-muted small py-3">No invoices yet.</td></tr>
            )}
          </tbody>
        </table>
      </div>

      <TaxInvoiceModal invoice={selectedInv} onClose={() => setSelectedInv(null)} />
    </div>
  );
};
