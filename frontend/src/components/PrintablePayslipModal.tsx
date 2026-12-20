import React, { useEffect } from "react";
import { createPortal } from "react-dom";
import { Printer, X } from "lucide-react";
import { amountToWordsINR, formatINR } from "../utils/formatters";
import r2sLogo from "../assets/r2s-wordmark.svg";

interface PrintablePayslipModalProps {
  payslip: any | null;
  companyName?: string;
  onClose: () => void;
}

export const PrintablePayslipModal: React.FC<PrintablePayslipModalProps> = ({
  payslip,
  companyName,
  onClose,
}) => {
  useEffect(() => {
    if (!payslip) return;
    document.body.classList.add("r2s-printing-modal");
    return () => {
      document.body.classList.remove("r2s-printing-modal");
    };
  }, [payslip]);

  if (!payslip) return null;

  const modalContent = (
    <div
      className="position-fixed top-0 start-0 w-100 h-100 d-flex align-items-center justify-content-center p-2 p-md-4 r2s-print-portal"
      style={{ background: "rgba(15, 23, 42, 0.6)", zIndex: 1090, overflowY: "auto" }}
    >
      <div
        className="bg-white text-dark shadow-lg w-100 r2s-print-sheet"
        style={{
          maxWidth: 780,
          maxHeight: "94vh",
          overflowY: "auto",
          borderRadius: 12,
          border: "1px solid #cbd5e1",
        }}
      >
        <div
          className="d-flex justify-content-between align-items-center px-4 py-2 border-bottom r2s-no-print"
          style={{ backgroundColor: "#f8fafc" }}
        >
          <span className="small fw-semibold text-muted">A4 Print-Ready Payslip Preview</span>
          <div className="d-flex gap-2">
            <button type="button" className="btn btn-sm btn-primary d-flex align-items-center gap-1" onClick={() => window.print()}>
              <Printer size={14} /> Print / Save PDF
            </button>
            <button type="button" className="btn btn-sm btn-outline-secondary" onClick={onClose} aria-label="Close payslip">
              <X size={14} />
            </button>
          </div>
        </div>

        <div className="p-4 p-md-5" style={{ fontSize: "0.86rem", color: "#0f172a" }}>
          <div
            className="d-flex flex-wrap justify-content-between align-items-center gap-3 pb-3 mb-3"
            style={{ borderBottom: "2px solid #122D42" }}
          >
            <div className="d-flex align-items-center gap-3">
              <div className="border rounded-2 p-1 bg-white" style={{ width: 58, height: 42 }}>
                <img src={r2sLogo} alt="R2S" style={{ width: "100%", height: "100%", objectFit: "contain", display: "block" }} />
              </div>
              <div>
                <h5 className="fw-bold mb-0" style={{ color: "#122D42" }}>
                  {companyName || "R2S HRMS Cloud"}
                </h5>
                <small className="text-muted">Salary Statement / Payslip</small>
              </div>
            </div>
            <div className="text-sm-end">
              <div className="fw-bold" style={{ color: "#122D42" }}>
                Pay Period: {String(payslip.month).padStart(2, "0")}/{payslip.year}
              </div>
              <div className="small text-muted">
                {payslip.employee_name} ({payslip.employee_code})
              </div>
            </div>
          </div>

          <div className="row g-2 small mb-4 p-2 rounded border" style={{ backgroundColor: "#f8fafc" }}>
            <div className="col-sm-4"><strong>Working Days:</strong> {payslip.working_days}</div>
            <div className="col-sm-4"><strong>Paid Days:</strong> {payslip.paid_days}</div>
            <div className="col-sm-4"><strong>LOP Days:</strong> {payslip.lop_days}</div>
          </div>

          <div className="row g-3 small mb-4">
            <div className="col-md-6">
              <table className="table table-sm table-bordered mb-0">
                <thead>
                  <tr style={{ backgroundColor: "#122D42", color: "#ffffff" }}>
                    <th style={{ backgroundColor: "#122D42", color: "#ffffff" }}>Earnings</th>
                    <th className="text-end" style={{ backgroundColor: "#122D42", color: "#ffffff" }}>Amount</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(payslip.earnings_breakdown || {}).map(([k, v]: any) => (
                    <tr key={k}>
                      <td>{k}</td>
                      <td className="text-end fw-medium">₹{formatINR(v)}</td>
                    </tr>
                  ))}
                  <tr className="table-light fw-bold">
                    <td>Gross Earnings</td>
                    <td className="text-end">₹{formatINR(payslip.gross_earnings)}</td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div className="col-md-6">
              <table className="table table-sm table-bordered mb-0">
                <thead>
                  <tr style={{ backgroundColor: "#122D42", color: "#ffffff" }}>
                    <th style={{ backgroundColor: "#122D42", color: "#ffffff" }}>Deductions</th>
                    <th className="text-end" style={{ backgroundColor: "#122D42", color: "#ffffff" }}>Amount</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(payslip.deductions_breakdown || {}).map(([k, v]: any) => (
                    <tr key={k}>
                      <td>{k}</td>
                      <td className="text-end fw-medium">₹{formatINR(v)}</td>
                    </tr>
                  ))}
                  <tr className="table-light fw-bold">
                    <td>Total Deductions</td>
                    <td className="text-end">₹{formatINR(payslip.total_deductions)}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <div
            className="p-3 rounded-2 d-flex flex-wrap justify-content-between align-items-center mb-3"
            style={{ backgroundColor: "#ecfdf5", border: "1px solid #a7f3d0", color: "#065f46" }}
          >
            <div>
              <div className="fw-bold fs-6">Net Payable: ₹{formatINR(payslip.net_pay)}</div>
              <div className="small">({amountToWordsINR(payslip.net_pay)})</div>
            </div>
            <div className="small text-end">Employer Statutory Summary Included</div>
          </div>

          <div className="text-muted small border-top pt-2 d-flex flex-wrap justify-content-between gap-2">
            <span>
              Employer Contributions: PF ₹{formatINR(payslip.pf_employer)} · ESI ₹{formatINR(payslip.esi_employer)} · LWF ₹{formatINR(payslip.lwf_employer)} · Gratuity ₹{formatINR(payslip.gratuity_accrual)}
            </span>
            <span>System-generated payslip</span>
          </div>
        </div>
      </div>
    </div>
  );

  return createPortal(modalContent, document.body);
};
