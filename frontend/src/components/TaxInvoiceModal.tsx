import React, { useEffect } from "react";
import { createPortal } from "react-dom";
import { Printer, X } from "lucide-react";
import { StatusBadge } from "./StatusBadge";
import { amountToWordsINR, formatINR } from "../utils/formatters";
import r2sLogo from "../assets/r2s-wordmark.svg";

interface TaxInvoiceModalProps {
  invoice: any | null;
  onClose: () => void;
}

export const TaxInvoiceModal: React.FC<TaxInvoiceModalProps> = ({ invoice, onClose }) => {
  useEffect(() => {
    if (!invoice) return;
    document.body.classList.add("r2s-printing-modal");
    return () => {
      document.body.classList.remove("r2s-printing-modal");
    };
  }, [invoice]);

  if (!invoice) return null;

  const totalTax = Number(invoice.tax_amount || 0);
  const cgst = (totalTax / 2).toFixed(2);
  const sgst = (totalTax - Number(cgst)).toFixed(2);
  const issuedDateStr = invoice.issued_at
    ? new Date(invoice.issued_at).toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" })
    : invoice.billing_period_start;

  const billingLocation = [
    invoice.company_address,
    [invoice.company_city, invoice.company_state, invoice.company_pincode].filter(Boolean).join(", "),
    invoice.company_country,
  ]
    .filter(Boolean)
    .join(" · ");

  const modalContent = (
    <div
      className="position-fixed top-0 start-0 w-100 h-100 d-flex align-items-center justify-content-center p-2 p-md-4 r2s-print-portal"
      style={{ background: "rgba(15, 23, 42, 0.6)", zIndex: 1090, overflowY: "auto" }}
    >
      <div
        className="bg-white text-dark shadow-lg w-100 r2s-print-sheet"
        style={{
          maxWidth: 820,
          maxHeight: "94vh",
          overflowY: "auto",
          borderRadius: 12,
          border: "1px solid #cbd5e1",
        }}
      >
        {/* Screen-only Action Toolbar */}
        <div
          className="d-flex justify-content-between align-items-center px-4 py-2 border-bottom r2s-no-print"
          style={{ backgroundColor: "#f8fafc" }}
        >
          <span className="small fw-semibold text-muted">A4 Print-Ready GST Tax Invoice Preview</span>
          <div className="d-flex gap-2">
            <button type="button" className="btn btn-sm btn-primary d-inline-flex align-items-center gap-1" onClick={() => window.print()}>
              <Printer size={14} /> Print / Save PDF
            </button>
            <button type="button" className="btn btn-sm btn-outline-secondary" onClick={onClose} aria-label="Close invoice">
              <X size={14} />
            </button>
          </div>
        </div>

        {/* Printable Tax Invoice Document */}
        <div className="p-4 p-md-5" style={{ fontSize: "0.86rem", color: "#0f172a" }}>
          {/* Top Brand & TAX INVOICE Banner */}
          <div
            className="d-flex flex-wrap justify-content-between align-items-start gap-3 pb-3 mb-4"
            style={{ borderBottom: "2px solid #122D42" }}
          >
            <div className="d-flex align-items-center gap-3">
              <div
                className="d-flex align-items-center justify-content-center rounded-2 border p-1 bg-white"
                style={{ width: 64, height: 46 }}
              >
                <img
                  src={r2sLogo}
                  alt="R2S HRMS Cloud"
                  style={{ width: "100%", height: "100%", objectFit: "contain", display: "block" }}
                />
              </div>
              <div>
                <h5 className="fw-bold mb-0" style={{ color: "#122D42" }}>
                  {invoice.platform_name || "R2S HRMS Cloud"}
                </h5>
                <div className="text-muted" style={{ fontSize: "0.78rem" }}>
                  Enterprise SaaS HRMS Platform · SAC Code: 998314
                </div>
                <div className="text-muted" style={{ fontSize: "0.78rem" }}>
                  Support: {invoice.platform_support_email || "support@r2shrms.com"}
                </div>
              </div>
            </div>

            <div className="text-sm-end">
              <div
                className="d-inline-block fw-bold px-3 py-1 rounded-1 mb-2"
                style={{
                  backgroundColor: "#122D42",
                  color: "#ffffff",
                  letterSpacing: "0.08em",
                  fontSize: "0.95rem",
                }}
              >
                TAX INVOICE
              </div>
              <div className="small">
                <strong>Invoice No:</strong> <span className="font-monospace">{invoice.invoice_number}</span>
              </div>
              <div className="small">
                <strong>Issue Date:</strong> {issuedDateStr}
              </div>
              <div className="small">
                <strong>Due Date:</strong> {invoice.due_date}
              </div>
            </div>
          </div>

          {/* Two-Column Party & Subscription Metadata Boxes */}
          <div className="row g-3 mb-4">
            <div className="col-sm-6">
              <div className="p-3 rounded-2 h-100" style={{ border: "1px solid #cbd5e1", backgroundColor: "#f8fafc" }}>
                <div className="text-uppercase fw-bold mb-1" style={{ fontSize: "0.7rem", color: "#475569", letterSpacing: "0.05em" }}>
                  Billed To (Customer)
                </div>
                <div className="fw-bold" style={{ fontSize: "0.95rem", color: "#122D42" }}>
                  {invoice.legal_company_name || invoice.company_name}
                </div>
                <div className="text-muted small mb-1">
                  Workspace: {invoice.company_name} ({invoice.tenant_code})
                </div>
                {billingLocation && (
                  <div className="small text-secondary mb-1">{billingLocation}</div>
                )}
                {invoice.company_email && (
                  <div className="small">Email: {invoice.company_email}</div>
                )}
                {invoice.company_phone && (
                  <div className="small">Phone: {invoice.company_phone}</div>
                )}
              </div>
            </div>

            <div className="col-sm-6">
              <div className="p-3 rounded-2 h-100" style={{ border: "1px solid #cbd5e1", backgroundColor: "#ffffff" }}>
                <div className="text-uppercase fw-bold mb-1" style={{ fontSize: "0.7rem", color: "#475569", letterSpacing: "0.05em" }}>
                  Subscription &amp; Billing Details
                </div>
                <div className="d-flex justify-content-between py-1 border-bottom">
                  <span className="text-muted">Plan</span>
                  <strong>{invoice.plan_name || "R2S Subscription"} ({invoice.billing_cycle || "Monthly"})</strong>
                </div>
                <div className="d-flex justify-content-between py-1 border-bottom">
                  <span className="text-muted">Service Period</span>
                  <strong>{invoice.billing_period_start} to {invoice.billing_period_end}</strong>
                </div>
                <div className="d-flex justify-content-between py-1 border-bottom">
                  <span className="text-muted">Place of Supply</span>
                  <span>{invoice.company_state || invoice.company_country || "India"}</span>
                </div>
                <div className="d-flex justify-content-between align-items-center pt-2">
                  <span className="text-muted">Invoice Status</span>
                  <StatusBadge status={invoice.status} />
                </div>
              </div>
            </div>
          </div>

          {/* Itemized SaaS Billing Table */}
          <div className="table-responsive mb-4">
            <table className="table table-bordered align-middle mb-0" style={{ borderColor: "#cbd5e1" }}>
              <thead>
                <tr style={{ backgroundColor: "#122D42", color: "#ffffff" }}>
                  <th style={{ width: 42, backgroundColor: "#122D42", color: "#ffffff" }}>#</th>
                  <th style={{ backgroundColor: "#122D42", color: "#ffffff" }}>Description of Service</th>
                  <th className="text-center" style={{ backgroundColor: "#122D42", color: "#ffffff" }}>SAC</th>
                  <th className="text-end" style={{ backgroundColor: "#122D42", color: "#ffffff" }}>Qty (Seats)</th>
                  <th className="text-end" style={{ backgroundColor: "#122D42", color: "#ffffff" }}>Unit Rate</th>
                  <th className="text-end" style={{ backgroundColor: "#122D42", color: "#ffffff" }}>Taxable Amount</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td className="text-center">1</td>
                  <td>
                    <div className="fw-semibold">
                      {invoice.plan_name || "R2S HRMS Cloud Subscription"} ({invoice.billing_cycle || "Monthly"})
                    </div>
                    <div className="text-muted" style={{ fontSize: "0.75rem" }}>
                      SaaS Multi-Tenant HRMS License · Period {invoice.billing_period_start} to {invoice.billing_period_end}
                    </div>
                  </td>
                  <td className="text-center font-monospace">998314</td>
                  <td className="text-end">{invoice.employee_count}</td>
                  <td className="text-end">₹{formatINR(invoice.unit_price)}</td>
                  <td className="text-end fw-semibold">₹{formatINR(invoice.subtotal)}</td>
                </tr>
              </tbody>
            </table>
          </div>

          {/* Tax Breakdown & Amount in Words */}
          <div className="row g-3 align-items-stretch mb-4">
            <div className="col-sm-7">
              <div className="p-3 rounded-2 h-100 d-flex flex-column justify-content-between" style={{ border: "1px solid #cbd5e1", backgroundColor: "#f8fafc" }}>
                <div>
                  <div className="text-uppercase fw-bold mb-1" style={{ fontSize: "0.7rem", color: "#475569", letterSpacing: "0.05em" }}>
                    Amount Chargeable (In Words)
                  </div>
                  <div className="fw-semibold" style={{ color: "#122D42" }}>
                    {invoice.currency || "INR"} · {amountToWordsINR(invoice.total_amount)}
                  </div>
                </div>

                <div className="mt-3 pt-2 border-top small">
                  {invoice.paid_at ? (
                    <div className="text-success fw-medium">
                      Paid on {new Date(invoice.paid_at).toLocaleDateString("en-IN")} via{" "}
                      <strong>{invoice.payment_method || "Bank Transfer"}</strong>
                      {invoice.payment_reference ? ` · Ref: ${invoice.payment_reference}` : ""}
                    </div>
                  ) : (
                    <div className="text-muted">
                      <strong>Payment Terms:</strong> Due by {invoice.due_date}. Payable via NEFT / RTGS / UPI / Razorpay.
                    </div>
                  )}
                </div>
              </div>
            </div>

            <div className="col-sm-5">
              <table className="table table-sm table-bordered mb-0 h-100" style={{ borderColor: "#cbd5e1" }}>
                <tbody>
                  <tr>
                    <td className="text-muted">Taxable Subtotal</td>
                    <td className="text-end fw-medium">₹{formatINR(invoice.subtotal)}</td>
                  </tr>
                  <tr>
                    <td className="text-muted">CGST (9.00%)</td>
                    <td className="text-end">₹{formatINR(cgst)}</td>
                  </tr>
                  <tr>
                    <td className="text-muted">SGST (9.00%)</td>
                    <td className="text-end">₹{formatINR(sgst)}</td>
                  </tr>
                  <tr>
                    <td className="text-muted">Total GST (18.00%)</td>
                    <td className="text-end fw-medium">₹{formatINR(invoice.tax_amount)}</td>
                  </tr>
                  <tr style={{ backgroundColor: "#122D42", color: "#ffffff" }}>
                    <th style={{ backgroundColor: "#122D42", color: "#ffffff" }}>
                      Total Payable ({invoice.currency || "INR"})
                    </th>
                    <th className="text-end" style={{ backgroundColor: "#122D42", color: "#3DD2CC", fontSize: "0.98rem" }}>
                      ₹{formatINR(invoice.total_amount)}
                    </th>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          {/* Compliance Footer & Authorized Signatory */}
          <div className="row pt-4 mt-2 border-top align-items-end" style={{ borderColor: "#cbd5e1" }}>
            <div className="col-sm-7 text-muted" style={{ fontSize: "0.75rem" }}>
              <div className="fw-semibold text-dark mb-1">Declaration &amp; Notes</div>
              <div>1. Please quote Invoice No. <strong>{invoice.invoice_number}</strong> for all remittances.</div>
              <div>2. This is a computer-generated GST Tax Invoice from {invoice.platform_name || "R2S HRMS Cloud"}.</div>
            </div>
            <div className="col-sm-5 text-sm-end mt-3 mt-sm-0">
              <div className="small fw-semibold mb-4" style={{ color: "#122D42" }}>
                For {invoice.platform_name || "R2S HRMS Cloud"}
              </div>
              <div className="border-top d-inline-block pt-1 px-3 small text-muted" style={{ borderColor: "#64748b" }}>
                Authorized Signatory
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );

  return createPortal(modalContent, document.body);
};
