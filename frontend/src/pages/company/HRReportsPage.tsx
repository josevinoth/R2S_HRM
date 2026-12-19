import React, { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import api from "../../services/api";

export const HRReportsPage: React.FC = () => {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    api.get("/company/ops/reports/analytics/").then((res) => setData(res.data.data));
  }, []);

  if (!data) return <div className="text-center py-5"><div className="spinner-border text-primary" /></div>;

  return (
    <div>
      <h4 className="fw-bold mb-1">HR Analytics &amp; Reports</h4>
      <p className="text-muted small mb-4">Live workforce, payroll, expense, and hiring metrics from PostgreSQL</p>

      <div className="row g-4">
        <div className="col-lg-6">
          <div className="r2s-card p-3 h-100">
            <h6 className="fw-bold mb-3">Headcount by Department</h6>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={data.headcount_by_department}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="department" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="count" fill="#2563eb" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="col-lg-6">
          <div className="r2s-card p-3 h-100">
            <h6 className="fw-bold mb-3">Monthly Payroll Trend (Gross vs Net)</h6>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={data.payroll_trend}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="period" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="gross" fill="#3dd2cc" radius={[6, 6, 0, 0]} />
                <Bar dataKey="net" fill="#122d42" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="col-lg-6">
          <div className="r2s-card p-3 h-100">
            <h6 className="fw-bold mb-3">Expense Spend by Category</h6>
            <table className="table table-sm mb-0">
              <thead className="table-light"><tr><th>Category</th><th className="text-end">Total (₹)</th></tr></thead>
              <tbody>
                {data.expense_by_category.map((e: any) => (
                  <tr key={e.category}><td className="small">{e.category}</td><td className="small text-end fw-semibold">₹{e.amount.toLocaleString("en-IN")}</td></tr>
                ))}
                {data.expense_by_category.length === 0 && <tr><td colSpan={2} className="text-muted small py-3 text-center">No expense data yet.</td></tr>}
              </tbody>
            </table>
          </div>
        </div>

        <div className="col-lg-6">
          <div className="r2s-card p-3 h-100">
            <h6 className="fw-bold mb-3">Recruitment Funnel</h6>
            <table className="table table-sm mb-0">
              <thead className="table-light"><tr><th>Stage</th><th className="text-end">Candidates</th></tr></thead>
              <tbody>
                {data.recruitment_pipeline.map((p: any) => (
                  <tr key={p.stage}><td className="small">{p.stage}</td><td className="small text-end fw-semibold">{p.count}</td></tr>
                ))}
                {data.recruitment_pipeline.length === 0 && <tr><td colSpan={2} className="text-muted small py-3 text-center">No recruitment data yet.</td></tr>}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};
