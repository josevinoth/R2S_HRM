import React, { useEffect, useState } from "react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";

export const BillingPage: React.FC = () => {
  const [invoices, setInvoices] = useState<any[]>([]);

  useEffect(() => {
    api.get("/saas/invoices/").then((res) => setInvoices(res.data.results || []));
  }, []);

  return (
    <div>
      <h4 className="fw-bold mb-1">Billing &amp; Invoices</h4>
      <p className="text-muted small mb-4">SaaS invoices and Razorpay integration foundation</p>

      <div className="r2s-card overflow-hidden">
        <div className="table-responsive">
          <table className="table table-hover align-middle mb-0">
            <thead className="table-light">
              <tr>
                <th>Invoice #</th>
                <th>Company</th>
                <th>Employees</th>
                <th>Subtotal</th>
                <th>GST (18%)</th>
                <th>Total</th>
                <th>Due Date</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {invoices.map((inv) => (
                <tr key={inv.id}>
                  <td className="fw-semibold small">{inv.invoice_number}</td>
                  <td className="small">{inv.company_name}</td>
                  <td className="small">{inv.employee_count}</td>
                  <td className="small">₹{inv.subtotal}</td>
                  <td className="small">₹{inv.tax_amount}</td>
                  <td className="fw-semibold small">₹{inv.total_amount}</td>
                  <td className="small">{inv.due_date}</td>
                  <td><StatusBadge status={inv.status} /></td>
                </tr>
              ))}
              {invoices.length === 0 && (
                <tr><td colSpan={8} className="text-center text-muted py-4 small">No invoices generated yet.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
