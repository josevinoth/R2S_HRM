import React, { useEffect, useState } from "react";
import { Printer } from "lucide-react";
import api from "../../services/api";
import { useAuth } from "../../contexts/AuthContext";
import { PrintablePayslipModal } from "../../components/PrintablePayslipModal";

export const MyPayslipsPage: React.FC = () => {
  const { tenant } = useAuth();
  const [data, setData] = useState<any>(null);
  const [activePayslip, setActivePayslip] = useState<any>(null);
  const [decl, setDecl] = useState({
    financial_year: "2026-2027",
    tax_regime: "New",
    section_80c: "0",
    section_80d: "0",
    hra_rent_annual: "0",
  });
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api.get("/company/payroll/ess/").then((res) => {
      setData(res.data);
      if (res.data.declaration) {
        setDecl({
          financial_year: res.data.declaration.financial_year,
          tax_regime: res.data.declaration.tax_regime,
          section_80c: res.data.declaration.section_80c,
          section_80d: res.data.declaration.section_80d,
          hra_rent_annual: res.data.declaration.hra_rent_annual,
        });
      }
    });
  }, []);

  const saveDecl = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaved(false);
    await api.post("/company/payroll/ess/", decl);
    setSaved(true);
  };

  if (!data) return <div className="text-center py-5"><div className="spinner-border text-primary" /></div>;

  const sal = data.salary_structure;

  return (
    <div>
      <h4 className="fw-bold mb-1">My Payslips, Salary &amp; Tax Declarations</h4>
      <p className="text-muted small mb-4">View your active salary structure, download monthly payslips, and submit IT declarations</p>

      {sal && (
        <div className="r2s-card p-4 mb-4">
          <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
            <div>
              <h6 className="fw-bold mb-0">My Active Salary Structure</h6>
              <div className="text-muted small">
                Effective From: {sal.effective_from} · State: {sal.work_state} · Tax Regime: {sal.tax_regime}
              </div>
            </div>
            <div className="d-flex flex-wrap gap-1">
              {sal.pf_applicable && <span className="badge bg-primary-subtle text-primary">PF</span>}
              {sal.esi_applicable && <span className="badge bg-info-subtle text-info-emphasis">ESI</span>}
              {sal.pt_applicable && <span className="badge bg-secondary-subtle text-body">PT</span>}
              {sal.lwf_applicable && <span className="badge bg-secondary-subtle text-body">LWF</span>}
            </div>
          </div>
          <div className="row g-3 small">
            <div className="col-6 col-md-2">
              <div className="text-muted">Annual CTC</div>
              <div className="fw-bold fs-6 text-primary">₹{Number(sal.ctc_annual).toLocaleString("en-IN")}</div>
            </div>
            <div className="col-6 col-md-2">
              <div className="text-muted">Monthly Gross</div>
              <div className="fw-bold fs-6 text-success">₹{Number(sal.monthly_gross_fixed).toLocaleString("en-IN")}</div>
            </div>
            <div className="col-6 col-md-2">
              <div className="text-muted">Basic / mo</div>
              <div className="fw-semibold">₹{Number(sal.basic_monthly).toLocaleString("en-IN")}</div>
            </div>
            <div className="col-6 col-md-2">
              <div className="text-muted">HRA / mo</div>
              <div className="fw-semibold">₹{Number(sal.hra_monthly).toLocaleString("en-IN")}</div>
            </div>
            <div className="col-6 col-md-2">
              <div className="text-muted">Special Allow / mo</div>
              <div className="fw-semibold">₹{Number(sal.special_allowance_monthly).toLocaleString("en-IN")}</div>
            </div>
            <div className="col-6 col-md-2">
              <div className="text-muted">Other Allow / mo</div>
              <div className="fw-semibold">₹{Number(sal.other_allowances_monthly).toLocaleString("en-IN")}</div>
            </div>
          </div>
        </div>
      )}

      <div className="row g-4">
        <div className="col-lg-7">
          <div className="r2s-card p-4 h-100">
            <h6 className="fw-bold mb-3">Published Payslips</h6>
            <table className="table table-sm mb-0">
              <thead className="table-light">
                <tr><th>Month/Year</th><th>Gross</th><th>Deductions</th><th>TDS</th><th>Net Pay</th><th></th></tr>
              </thead>
              <tbody>
                {(data.payslips || []).map((p: any) => (
                  <tr key={p.id}>
                    <td className="small fw-semibold">{p.month}/{p.year}</td>
                    <td className="small">₹{p.gross_earnings}</td>
                    <td className="small">₹{p.total_deductions}</td>
                    <td className="small">₹{p.tds}</td>
                    <td className="small fw-bold text-success">₹{p.net_pay}</td>
                    <td className="text-end">
                      <button type="button" onClick={() => setActivePayslip(p)} className="btn btn-sm btn-outline-primary py-0 px-2">
                        <Printer size={13} className="me-1" /> Print
                      </button>
                    </td>
                  </tr>
                ))}
                {(!data.payslips || data.payslips.length === 0) && (
                  <tr><td colSpan={6} className="text-muted small py-3 text-center">No published payslips yet.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        <div className="col-lg-5">
          <form onSubmit={saveDecl} className="r2s-card p-4">
            <h6 className="fw-bold mb-3">IT Declaration (FY {decl.financial_year})</h6>
            {saved && <div className="alert alert-success py-2 small">Declaration saved.</div>}
            <div className="mb-2">
              <label className="form-label small fw-medium">Tax Regime</label>
              <select className="form-select form-select-sm" value={decl.tax_regime} onChange={(e) => setDecl({ ...decl, tax_regime: e.target.value })}>
                <option value="New">New Tax Regime</option>
                <option value="Old">Old Tax Regime</option>
              </select>
            </div>
            <div className="mb-2">
              <label className="form-label small fw-medium">Section 80C (Annual ₹)</label>
              <input type="number" className="form-control form-control-sm" value={decl.section_80c} onChange={(e) => setDecl({ ...decl, section_80c: e.target.value })} />
            </div>
            <div className="mb-2">
              <label className="form-label small fw-medium">Section 80D Health Insurance (₹)</label>
              <input type="number" className="form-control form-control-sm" value={decl.section_80d} onChange={(e) => setDecl({ ...decl, section_80d: e.target.value })} />
            </div>
            <div className="mb-3">
              <label className="form-label small fw-medium">Annual HRA Rent Paid (₹)</label>
              <input type="number" className="form-control form-control-sm" value={decl.hra_rent_annual} onChange={(e) => setDecl({ ...decl, hra_rent_annual: e.target.value })} />
            </div>
            <button type="submit" disabled={!data.employee} className="btn btn-sm btn-primary w-100">Save Declaration</button>
          </form>
        </div>
      </div>

      <PrintablePayslipModal
        payslip={activePayslip}
        companyName={tenant?.company_name}
        onClose={() => setActivePayslip(null)}
      />
    </div>
  );
};
