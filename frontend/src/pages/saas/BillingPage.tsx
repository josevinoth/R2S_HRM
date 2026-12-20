import React, { useEffect, useState } from "react";
import { CheckCircle2, Printer } from "lucide-react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";
import { TaxInvoiceModal } from "../../components/TaxInvoiceModal";

export const BillingPage: React.FC = () => {
  const [invoices, setInvoices] = useState<any[]>([]);
  const [selectedInvoice, setSelectedInvoice] = useState<any | null>(null);
  const [payModalInv, setPayModalInv] = useState<any | null>(null);
  const [payMethod, setPayMethod] = useState("Bank Transfer / NEFT");
  const [payRef, setPayRef] = useState("");
  const [msg, setMsg] = useState("");

  const load = () => {
    api.get("/saas/invoices/").then((res) => setInvoices(res.data.results || []));
  };

  useEffect(() => {
    load();
  }, []);

  const handleRecordPayment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!payModalInv) return;
    await api.post(`/saas/invoices/${payModalInv.id}/record-payment/`, {
      payment_method: payMethod,
      payment_reference: payRef,
    });
    setMsg(`Payment recorded for invoice ${payModalInv.invoice_number}.`);
    setPayModalInv(null);
    setPayRef("");
    load();
  };

  return (
    <div>
      <h4 className="fw-bold mb-1">Billing &amp; Invoices</h4>
      <p className="text-muted small mb-4">SaaS invoices, GST receipts, and Razorpay / offline payment recording</p>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}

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
                <th className="text-end">Actions</th>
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
                  <td className="text-end">
                    <div className="btn-group btn-group-sm">
                      <button className="btn btn-outline-primary" onClick={() => setSelectedInvoice(inv)}>
                        <Printer size={14} className="me-1" /> Tax Invoice
                      </button>
                      {inv.status !== "Paid" && (
                        <button className="btn btn-outline-success" onClick={() => setPayModalInv(inv)}>
                          <CheckCircle2 size={14} className="me-1" /> Record Payment
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
              {invoices.length === 0 && (
                <tr><td colSpan={9} className="text-center text-muted py-4 small">No invoices generated yet.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {payModalInv && (
        <div className="position-fixed top-0 start-0 w-100 h-100 d-flex align-items-center justify-content-center p-3" style={{ background: "rgba(15, 23, 42, 0.55)", zIndex: 1090 }}>
          <form onSubmit={handleRecordPayment} className="r2s-card p-4 shadow-lg w-100" style={{ maxWidth: 420 }}>
            <h6 className="fw-bold mb-2">Record Payment — {payModalInv.invoice_number}</h6>
            <p className="small text-muted mb-3">Amount: ₹{payModalInv.total_amount}</p>
            <div className="mb-2">
              <label className="form-label small fw-medium">Payment Method</label>
              <select className="form-select form-select-sm" value={payMethod} onChange={(e) => setPayMethod(e.target.value)}>
                <option value="Bank Transfer / NEFT">Bank Transfer / NEFT</option>
                <option value="Razorpay Checkout">Razorpay Checkout</option>
                <option value="UPI / Corporate Card">UPI / Corporate Card</option>
              </select>
            </div>
            <div className="mb-3">
              <label className="form-label small fw-medium">Transaction / UTR Reference</label>
              <input className="form-control form-control-sm" placeholder="UTR / Razorpay Payment ID" required value={payRef} onChange={(e) => setPayRef(e.target.value)} />
            </div>
            <div className="d-flex gap-2 justify-content-end">
              <button type="button" className="btn btn-sm btn-outline-secondary" onClick={() => setPayModalInv(null)}>Cancel</button>
              <button type="submit" className="btn btn-sm btn-success">Mark Paid</button>
            </div>
          </form>
        </div>
      )}

      <TaxInvoiceModal invoice={selectedInvoice} onClose={() => setSelectedInvoice(null)} />
    </div>
  );
};
