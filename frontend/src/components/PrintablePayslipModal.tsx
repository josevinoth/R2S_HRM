import React from "react";
import { Printer, X } from "lucide-react";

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
  if (!payslip) return null;

  return (
    <div
      className="position-fixed top-0 start-0 w-100 h-100 d-flex align-items-center justify-content-center p-3"
      style={{ background: "rgba(15, 23, 42, 0.55)", zIndex: 1090 }}
    >
      <div className="r2s-print-letterhead shadow-lg w-100" style={{ maxWidth: 740, maxHeight: "92vh", overflowY: "auto" }}>
        <div className="d-flex justify-content-between align-items-center pb-3 mb-3 border-bottom">
          <div>
            <h5 className="fw-bold mb-0">{companyName || "R2S HRMS Cloud"} — Payslip</h5>
            <small className="text-muted">
              Pay Period: {payslip.month}/{payslip.year} · Employee: {payslip.employee_name} ({payslip.employee_code})
            </small>
          </div>
          <div className="d-flex gap-2 r2s-no-print">
            <button type="button" className="btn btn-sm btn-primary d-flex align-items-center gap-1" onClick={() => window.print()}>
              <Printer size={14} /> Print / Save PDF
            </button>
            <button type="button" className="btn btn-sm btn-outline-secondary" onClick={onClose}>
              <X size={14} />
            </button>
          </div>
        </div>

        <div className="row g-2 small mb-3 p-2 bg-light rounded">
          <div className="col-sm-4"><strong>Working Days:</strong> {payslip.working_days}</div>
          <div className="col-sm-4"><strong>Paid Days:</strong> {payslip.paid_days}</div>
          <div className="col-sm-4"><strong>LOP Days:</strong> {payslip.lop_days}</div>
        </div>

        <div className="row g-3 small mb-3">
          <div className="col-md-6">
            <h6 className="fw-bold text-primary">Earnings</h6>
            {Object.entries(payslip.earnings_breakdown || {}).map(([k, v]: any) => (
              <div key={k} className="d-flex justify-content-between border-bottom py-1">
                <span>{k}</span>
                <strong>₹{v}</strong>
              </div>
            ))}
            <div className="d-flex justify-content-between pt-2 fw-bold">
              <span>Gross Earnings</span>
              <span>₹{payslip.gross_earnings}</span>
            </div>
          </div>

          <div className="col-md-6">
            <h6 className="fw-bold text-danger">Deductions</h6>
            {Object.entries(payslip.deductions_breakdown || {}).map(([k, v]: any) => (
              <div key={k} className="d-flex justify-content-between border-bottom py-1">
                <span>{k}</span>
                <strong>₹{v}</strong>
              </div>
            ))}
            <div className="d-flex justify-content-between pt-2 fw-bold">
              <span>Total Deductions</span>
              <span>₹{payslip.total_deductions}</span>
            </div>
          </div>
        </div>

        <div className="p-3 rounded-3 bg-success-subtle text-success d-flex justify-content-between align-items-center fw-bold fs-6 mb-3">
          <span>Net Payable</span>
          <span>₹{payslip.net_pay}</span>
        </div>

        <div className="text-muted" style={{ fontSize: "0.75rem" }}>
          Employer Statutory Contributions: PF ₹{payslip.pf_employer} · ESI ₹{payslip.esi_employer} · LWF ₹{payslip.lwf_employer} · Gratuity Accrual ₹{payslip.gratuity_accrual}
        </div>
      </div>
    </div>
  );
};
