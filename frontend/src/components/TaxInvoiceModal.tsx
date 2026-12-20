import React from "react";
import { Printer, X } from "lucide-react";
import { StatusBadge } from "./StatusBadge";

interface TaxInvoiceModalProps {
  invoice: any | null;
  onClose: () => void;
}

export const TaxInvoiceModal: React.FC<TaxInvoiceModalProps> = ({ invoice, onClose }) => {
  if (!invoice) return null;

  return (
    <div
      className="position-fixed top-0 start-0 w-100 h-100 d-flex align-items-center justify-content-center p-3"
      style={{ background: "rgba(15, 23, 42, 0.55)", zIndex: 1090 }}
    >
      <div className="r2s-card p-4 shadow-lg w-100" style={{ maxWidth: 680 }}>
        <div className="d-flex justify-content-between align-items-center pb-3 mb-3 border-bottom">
          <div>
            <h5 className="fw-bold mb-0">TAX INVOICE — {invoice.invoice_number}</h5>
            <small className="text-muted">R2S HRMS Cloud · Enterprise SaaS Billing</small>
          </div>
          <div className="d-flex gap-2">
            <button type="button" className="btn btn-sm btn-primary" onClick={() => window.print()}>
              <Printer size={14} className="me-1" /> Print
            </button>
            <button type="button" className="btn btn-sm btn-outline-secondary" onClick={onClose}>
              <X size={14} />
            </button>
          </div>
        </div>

        <div className="row g-3 small mb-4">
          <div className="col-sm-6">
            <div className="text-muted">Billed To:</div>
            <div className="fw-bold">{invoice.company_name}</div>
            <div>{invoice.tenant_code}</div>
            {invoice.company_email && <div>{invoice.company_email}</div>}
            {invoice.company_address && <div className="text-muted">{invoice.company_address}</div>}
          </div>
          <div className="col-sm-6 text-sm-end">
            <div><strong>Status:</strong> <StatusBadge status={invoice.status} /></div>
            <div className="mt-1"><strong>Plan:</strong> {invoice.plan_name || "Subscription"} ({invoice.billing_cycle || "Monthly"})</div>
            <div><strong>Period:</strong> {invoice.billing_period_start} to {invoice.billing_period_end}</div>
            <div><strong>Due Date:</strong> {invoice.due_date}</div>
            {invoice.paid_at && (
              <div className="text-success mt-1">
                <strong>Paid:</strong> {new Date(invoice.paid_at).toLocaleDateString()} ({invoice.payment_method})
                {invoice.payment_reference ? ` · Ref: ${invoice.payment_reference}` : ""}
              </div>
            )}
          </div>
        </div>

        <table className="table table-sm table-bordered mb-3">
          <thead className="table-light">
            <tr>
              <th>Description</th>
              <th className="text-end">Employees</th>
              <th className="text-end">Rate</th>
              <th className="text-end">Amount</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td className="small">{invoice.plan_name || "R2S HRMS Subscription"} ({invoice.billing_cycle})</td>
              <td className="small text-end">{invoice.employee_count}</td>
              <td className="small text-end">₹{invoice.unit_price}</td>
              <td className="small text-end">₹{invoice.subtotal}</td>
            </tr>
          </tbody>
          <tfoot>
            <tr>
              <td colSpan={3} className="text-end small">Subtotal</td>
              <td className="text-end small">₹{invoice.subtotal}</td>
            </tr>
            <tr>
              <td colSpan={3} className="text-end small">GST (18%)</td>
              <td className="text-end small">₹{invoice.tax_amount}</td>
            </tr>
            <tr>
              <th colSpan={3} className="text-end">Total Payable ({invoice.currency || "INR"})</th>
              <th className="text-end">₹{invoice.total_amount}</th>
            </tr>
          </tfoot>
        </table>
      </div>
    </div>
  );
};
