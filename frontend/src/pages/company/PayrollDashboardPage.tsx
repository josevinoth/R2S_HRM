import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, IndianRupee, Play, Printer, Users } from "lucide-react";
import api from "../../services/api";
import { useAuth } from "../../contexts/AuthContext";
import { StatCard } from "../../components/StatCard";
import { StatusBadge } from "../../components/StatusBadge";

export const PayrollDashboardPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const now = new Date();
  const [month, setMonth] = useState(now.getMonth() + 1);
  const [year, setYear] = useState(now.getFullYear());
  const [runs, setRuns] = useState<any[]>([]);
  const [selectedRun, setSelectedRun] = useState<any>(null);
  const [payslips, setPayslips] = useState<any[]>([]);
  const [activePayslip, setActivePayslip] = useState<any>(null);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const canProcess = hasPermission("process_payroll");
  const canApprove = hasPermission("approve_payroll");

  const loadRuns = useCallback(async () => {
    const res = await api.get("/company/payroll/runs/");
    const list = res.data.results || [];
    setRuns(list);
    if (list.length && !selectedRun) {
      selectRun(list[0]);
    }
  }, []);

  useEffect(() => {
    loadRuns();
  }, [loadRuns]);

  const selectRun = async (run: any) => {
    setSelectedRun(run);
    const res = await api.get(`/company/payroll/runs/${run.id}/payslips/`);
    setPayslips(res.data.results || []);
  };

  const handleProcess = async () => {
    setMsg("");
    setErr("");
    try {
      const res = await api.post("/company/payroll/runs/process/", { month, year });
      setMsg(`Processed payroll for ${month}/${year}.`);
      await loadRuns();
      await selectRun(res.data.data);
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to process payroll.");
    }
  };

  const handleApprove = async (id: number) => {
    setMsg("");
    const res = await api.post(`/company/payroll/runs/${id}/approve/`);
    setMsg("Payroll approved and payslips published to employees.");
    await loadRuns();
    await selectRun(res.data.data);
  };

  const handleMarkPaid = async (id: number) => {
    const res = await api.post(`/company/payroll/runs/${id}/mark-paid/`);
    setMsg("Payroll marked as Paid.");
    await loadRuns();
    await selectRun(res.data.data);
  };

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">Indian Payroll Processing</h4>
          <p className="text-muted small mb-0">Monthly payroll runs, LOP integration, statutory deductions, and payslips</p>
        </div>
        {canProcess && (
          <div className="d-flex gap-2 align-items-center">
            <select className="form-select form-select-sm" style={{ width: 110 }} value={month} onChange={(e) => setMonth(Number(e.target.value))}>
              {Array.from({ length: 12 }, (_, i) => i + 1).map((m) => (
                <option key={m} value={m}>Month {m}</option>
              ))}
            </select>
            <input type="number" className="form-control form-control-sm" style={{ width: 90 }} value={year} onChange={(e) => setYear(Number(e.target.value))} />
            <button onClick={handleProcess} className="btn btn-primary btn-sm d-flex align-items-center gap-1">
              <Play size={15} /> Run Payroll
            </button>
          </div>
        )}
      </div>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      {selectedRun && (
        <div className="row g-3 mb-4">
          <div className="col-sm-6 col-xl-3">
            <StatCard title="Employees Paid" value={selectedRun.total_employees} subtitle={`Cycle ${selectedRun.month}/${selectedRun.year}`} icon={<Users size={20} />} />
          </div>
          <div className="col-sm-6 col-xl-3">
            <StatCard title="Total Gross" value={`₹${Number(selectedRun.total_gross).toLocaleString("en-IN")}`} icon={<IndianRupee size={20} />} accentClass="bg-info-subtle text-info-emphasis" />
          </div>
          <div className="col-sm-6 col-xl-3">
            <StatCard title="Total Deductions" value={`₹${Number(selectedRun.total_deductions).toLocaleString("en-IN")}`} icon={<IndianRupee size={20} />} accentClass="bg-warning-subtle text-warning-emphasis" />
          </div>
          <div className="col-sm-6 col-xl-3">
            <StatCard title="Net Pay" value={`₹${Number(selectedRun.total_net_pay).toLocaleString("en-IN")}`} icon={<CheckCircle2 size={20} />} accentClass="bg-success-subtle text-success" />
          </div>
        </div>
      )}

      <div className="row g-4">
        <div className="col-lg-4">
          <div className="r2s-card p-3 h-100">
            <h6 className="fw-bold mb-3">Payroll Runs</h6>
            {runs.map((r) => (
              <div
                key={r.id}
                onClick={() => selectRun(r)}
                className={`p-3 rounded-3 mb-2 border cursor-pointer ${selectedRun?.id === r.id ? "border-primary bg-primary-subtle bg-opacity-25" : "bg-white"}`}
                style={{ cursor: "pointer" }}
              >
                <div className="d-flex justify-content-between align-items-center mb-1">
                  <strong className="small">{r.month}/{r.year} (FY {r.financial_year})</strong>
                  <StatusBadge status={r.status === "Approved" || r.status === "Paid" ? "Active" : "Pending"} />
                </div>
                <div className="small text-muted mb-2">Net: ₹{Number(r.total_net_pay).toLocaleString("en-IN")} · {r.total_employees} emp</div>
                <div className="d-flex gap-2">
                  {r.status === "Processed" && canApprove && (
                    <button onClick={(e) => { e.stopPropagation(); handleApprove(r.id); }} className="btn btn-sm btn-success py-0 px-2">
                      Approve &amp; Publish
                    </button>
                  )}
                  {r.status === "Approved" && canApprove && (
                    <button onClick={(e) => { e.stopPropagation(); handleMarkPaid(r.id); }} className="btn btn-sm btn-outline-primary py-0 px-2">
                      Mark Paid
                    </button>
                  )}
                </div>
              </div>
            ))}
            {runs.length === 0 && <div className="text-muted small">No payroll runs processed yet.</div>}
          </div>
        </div>

        <div className="col-lg-8">
          <div className="r2s-card p-3 h-100">
            <h6 className="fw-bold mb-3">Generated Payslips</h6>
            <div className="table-responsive">
              <table className="table table-sm align-middle mb-0">
                <thead className="table-light">
                  <tr><th>Employee</th><th>Paid/LOP</th><th>Gross</th><th>PF+ESI+PT</th><th>TDS</th><th>Net Pay</th><th></th></tr>
                </thead>
                <tbody>
                  {payslips.map((ps) => {
                    const statDed = Number(ps.pf_employee) + Number(ps.esi_employee) + Number(ps.professional_tax) + Number(ps.lwf_employee);
                    return (
                      <tr key={ps.id}>
                        <td>
                          <div className="small fw-semibold">{ps.employee_name}</div>
                          <div className="text-muted" style={{ fontSize: "0.72rem" }}>{ps.employee_code}</div>
                        </td>
                        <td className="small">{ps.paid_days} / <span className="text-danger">{ps.lop_days}</span></td>
                        <td className="small">₹{ps.gross_earnings}</td>
                        <td className="small">₹{statDed.toFixed(2)}</td>
                        <td className="small">₹{ps.tds}</td>
                        <td className="small fw-bold text-success">₹{ps.net_pay}</td>
                        <td className="text-end">
                          <button onClick={() => setActivePayslip(ps)} className="btn btn-sm btn-outline-secondary py-0 px-2">
                            View
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                  {payslips.length === 0 && <tr><td colSpan={7} className="text-center text-muted small py-3">Select or run a payroll cycle to view payslips.</td></tr>}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      {activePayslip && (
        <div className="modal d-block bg-dark bg-opacity-50" tabIndex={-1}>
          <div className="modal-dialog modal-lg">
            <div className="modal-content">
              <div className="modal-header">
                <h6 className="modal-title fw-bold">
                  Payslip — {activePayslip.employee_name} ({activePayslip.month}/{activePayslip.year})
                </h6>
                <button type="button" className="btn-close" onClick={() => setActivePayslip(null)} />
              </div>
              <div className="modal-body small">
                <div className="row g-3 mb-3">
                  <div className="col-md-6">
                    <h6 className="fw-bold text-primary">Earnings</h6>
                    {Object.entries(activePayslip.earnings_breakdown || {}).map(([k, v]: any) => (
                      <div key={k} className="d-flex justify-content-between border-bottom py-1"><span>{k}</span><strong>₹{v}</strong></div>
                    ))}
                    <div className="d-flex justify-content-between pt-2 fw-bold"><span>Gross Earnings</span><span>₹{activePayslip.gross_earnings}</span></div>
                  </div>
                  <div className="col-md-6">
                    <h6 className="fw-bold text-danger">Deductions</h6>
                    {Object.entries(activePayslip.deductions_breakdown || {}).map(([k, v]: any) => (
                      <div key={k} className="d-flex justify-content-between border-bottom py-1"><span>{k}</span><strong>₹{v}</strong></div>
                    ))}
                    <div className="d-flex justify-content-between pt-2 fw-bold"><span>Total Deductions</span><span>₹{activePayslip.total_deductions}</span></div>
                  </div>
                </div>
                <div className="p-3 rounded-3 bg-success-subtle text-success d-flex justify-content-between align-items-center fw-bold fs-6">
                  <span>Net Payable</span>
                  <span>₹{activePayslip.net_pay}</span>
                </div>
              </div>
              <div className="modal-footer">
                <button onClick={() => window.print()} className="btn btn-sm btn-outline-primary d-flex align-items-center gap-1">
                  <Printer size={15} /> Print
                </button>
                <button onClick={() => setActivePayslip(null)} className="btn btn-sm btn-secondary">Close</button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
