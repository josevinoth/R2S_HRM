import React, { useEffect, useState } from "react";
import { Building2, CreditCard, IndianRupee, Users } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import api from "../../services/api";
import { StatCard } from "../../components/StatCard";
import { StatusBadge } from "../../components/StatusBadge";

interface DashboardData {
  total_companies: number;
  active_companies: number;
  suspended_companies: number;
  pending_companies: number;
  total_employees: number;
  active_subscriptions: number;
  expiring_subscriptions: number;
  monthly_recurring_revenue: string;
  annual_recurring_revenue: string;
  subscription_revenue: string;
  customer_growth: Array<{ month: string; count: number }>;
  recent_activity: Array<{
    id: number;
    action: string;
    module: string;
    user_email: string;
    tenant_code: string;
    success: boolean;
    timestamp: string;
  }>;
}

export const SaasDashboardPage: React.FC = () => {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get("/saas/dashboard/")
      .then((res) => setData(res.data.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="text-center py-5"><div className="spinner-border text-primary" /></div>;
  if (!data) return <div className="alert alert-danger">Failed to load dashboard metrics.</div>;

  return (
    <div>
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h4 className="fw-bold mb-1">SaaS Control Plane Dashboard</h4>
          <p className="text-muted small mb-0">Live multi-tenant platform metrics from PostgreSQL</p>
        </div>
      </div>

      <div className="row g-3 mb-4">
        <div className="col-sm-6 col-xl-3">
          <StatCard
            title="Customer Companies"
            value={data.total_companies}
            subtitle={`${data.active_companies} Active · ${data.suspended_companies} Suspended · ${data.pending_companies} Pending`}
            icon={<Building2 size={22} />}
          />
        </div>
        <div className="col-sm-6 col-xl-3">
          <StatCard
            title="Registered Employees"
            value={data.total_employees}
            subtitle="Across all active tenants"
            icon={<Users size={22} />}
            accentClass="bg-info-subtle text-info-emphasis"
          />
        </div>
        <div className="col-sm-6 col-xl-3">
          <StatCard
            title="Active Subscriptions"
            value={data.active_subscriptions}
            subtitle={`${data.expiring_subscriptions} expiring within 30 days`}
            icon={<CreditCard size={22} />}
            accentClass="bg-success-subtle text-success"
          />
        </div>
        <div className="col-sm-6 col-xl-3">
          <StatCard
            title="Monthly Recurring Revenue"
            value={`₹${Number(data.monthly_recurring_revenue).toLocaleString("en-IN")}`}
            subtitle={`ARR: ₹${Number(data.annual_recurring_revenue).toLocaleString("en-IN")}`}
            icon={<IndianRupee size={22} />}
            accentClass="bg-warning-subtle text-warning-emphasis"
          />
        </div>
      </div>

      <div className="row g-4">
        <div className="col-lg-6">
          <div className="r2s-card p-3 h-100">
            <h6 className="fw-bold mb-3">Customer Growth</h6>
            {data.customer_growth.length === 0 ? (
              <div className="text-muted small py-5 text-center">No customer registrations yet.</div>
            ) : (
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={data.customer_growth}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="month" />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#2563eb" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        <div className="col-lg-6">
          <div className="r2s-card p-3 h-100">
            <h6 className="fw-bold mb-3">Recent Platform Activity</h6>
            <div className="table-responsive">
              <table className="table table-sm align-middle mb-0">
                <thead className="table-light">
                  <tr>
                    <th>Action</th>
                    <th>Tenant</th>
                    <th>User</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {data.recent_activity.map((log) => (
                    <tr key={log.id}>
                      <td className="small fw-medium">{log.action}</td>
                      <td className="small text-muted">{log.tenant_code}</td>
                      <td className="small text-muted">{log.user_email}</td>
                      <td>
                        <StatusBadge status={log.success ? "Active" : "Suspended"} />
                      </td>
                    </tr>
                  ))}
                  {data.recent_activity.length === 0 && (
                    <tr>
                      <td colSpan={4} className="text-center text-muted small py-4">
                        No recent audit events.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
