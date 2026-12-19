import React, { useEffect, useState } from "react";
import { Download } from "lucide-react";
import api from "../../services/api";

export const StatutoryReportsPage: React.FC = () => {
  const [runs, setRuns] = useState<any[]>([]);
  const [runId, setRunId] = useState("");
  const [reportType, setReportType] = useState("PF");
  const [report, setReport] = useState<any>(null);

  useEffect(() => {
    api.get("/company/payroll/runs/").then((res) => {
      const list = res.data.results || [];
      setRuns(list);
      if (list.length) setRunId(String(list[0].id));
    });
  }, []);

  useEffect(() => {
    if (!runId) return;
    api.get(`/company/payroll/runs/${runId}/statutory-report/`, { params: { type: reportType } })
      .then((res) => setReport(res.data.data));
  }, [runId, reportType]);

  const downloadCsv = () => {
    if (!report) return;
    const headers = ["Employee Code", "Employee Name", "UAN", "ESIC", "Gross", "Employee Share", "Employer Share", "Total"];
    const lines = [
      headers.join(","),
      ...report.rows.map((r: any) =>
        [r.employee_code, `"${r.employee_name}"`, r.uan_number, r.esic_number, r.gross_earnings, r.employee_amount, r.employer_amount, r.total].join(",")
      ),
    ];
    const blob = new Blob([lines.join("\n")], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `R2S_${reportType}_${report.month}_${report.year}.csv`;
    a.click();
  };

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">Statutory &amp; Compliance Reports</h4>
          <p className="text-muted small mb-0">PF ECR, ESIC, Professional Tax, TDS, LWF, and Bank Advice</p>
        </div>
        <div className="d-flex gap-2">
          <select className="form-select form-select-sm" value={runId} onChange={(e) => setRunId(e.target.value)}>
            {runs.map((r) => <option key={r.id} value={r.id}>{r.month}/{r.year}</option>)}
          </select>
          <select className="form-select form-select-sm" value={reportType} onChange={(e) => setReportType(e.target.value)}>
            <option value="PF">PF ECR</option>
            <option value="ESI">ESIC</option>
            <option value="PT">Professional Tax</option>
            <option value="TDS">TDS / Income Tax</option>
            <option value="LWF">LWF</option>
            <option value="BANK">Bank Advice (Net Pay)</option>
          </select>
          <button onClick={downloadCsv} disabled={!report} className="btn btn-sm btn-primary d-flex align-items-center gap-1">
            <Download size={15} /> Export CSV
          </button>
        </div>
      </div>

      {report ? (
        <div className="r2s-card p-4">
          <div className="row g-3 mb-3 small">
            <div className="col-md-4"><strong>Total Employee Share:</strong> ₹{report.total_employee_amount}</div>
            <div className="col-md-4"><strong>Total Employer Share:</strong> ₹{report.total_employer_amount}</div>
            <div className="col-md-4"><strong>Grand Total Payable:</strong> ₹{report.grand_total}</div>
          </div>
          <div className="table-responsive">
            <table className="table table-sm mb-0">
              <thead className="table-light">
                <tr><th>Code</th><th>Employee</th><th>Gross</th><th>Employee</th><th>Employer</th><th>Total</th></tr>
              </thead>
              <tbody>
                {report.rows.map((r: any) => (
                  <tr key={r.employee_code}>
                    <td className="small fw-semibold">{r.employee_code}</td>
                    <td className="small">{r.employee_name}</td>
                    <td className="small">₹{r.gross_earnings}</td>
                    <td className="small">₹{r.employee_amount}</td>
                    <td className="small">₹{r.employer_amount}</td>
                    <td className="small fw-bold">₹{r.total}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div className="r2s-card p-4 text-muted small">Process a payroll run to generate statutory reports.</div>
      )}
    </div>
  );
};
