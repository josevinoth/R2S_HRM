import React, { useEffect, useState } from "react";
import { Building2, CreditCard, MapPin, Users } from "lucide-react";
import api from "../../services/api";
import { useAuth } from "../../contexts/AuthContext";
import { StatCard } from "../../components/StatCard";
import { HRReportsPage } from "./HRReportsPage";
import { EssDashboardPage } from "./EssDashboardPage";

const BasicCompanyOverview: React.FC = () => {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    api.get("/company/dashboard/").then((res) => setData(res.data.data));
  }, []);

  if (!data) return <div className="text-center py-5"><div className="spinner-border text-primary" /></div>;

  return (
    <div>
      <h4 className="fw-bold mb-1">{data.company_name}</h4>
      <p className="text-muted small mb-4">Tenant Code: {data.tenant_code} · Company Administration</p>

      <div className="row g-3 mb-4">
        <div className="col-sm-6 col-xl-3">
          <StatCard title="Active Users" value={data.active_users} icon={<Users size={22} />} />
        </div>
        <div className="col-sm-6 col-xl-3">
          <StatCard
            title="Registered Employees"
            value={`${data.total_employees} / ${data.employee_limit}`}
            icon={<Building2 size={22} />}
            accentClass="bg-info-subtle text-info-emphasis"
          />
        </div>
        <div className="col-sm-6 col-xl-3">
          <StatCard
            title="Branches"
            value={data.branches_count}
            icon={<MapPin size={22} />}
            accentClass="bg-success-subtle text-success"
          />
        </div>
        <div className="col-sm-6 col-xl-3">
          <StatCard
            title="Subscription Plan"
            value={data.subscription?.plan_name || "None"}
            subtitle={data.subscription ? `${data.subscription.status} · Ends ${data.subscription.end_date}` : ""}
            icon={<CreditCard size={22} />}
            accentClass="bg-warning-subtle text-warning-emphasis"
          />
        </div>
      </div>

      <div className="r2s-card p-3">
        <h6 className="fw-bold mb-3">Recent Company Activity</h6>
        <div className="table-responsive">
          <table className="table table-sm mb-0">
            <thead className="table-light">
              <tr><th>Action</th><th>Module</th><th>User</th><th>Timestamp</th></tr>
            </thead>
            <tbody>
              {(data.recent_activity || []).map((a: any) => (
                <tr key={a.id}>
                  <td className="small fw-medium">{a.action}</td>
                  <td className="small">{a.module}</td>
                  <td className="small">{a.user_email}</td>
                  <td className="small text-muted">{new Date(a.timestamp).toLocaleString()}</td>
                </tr>
              ))}
              {(!data.recent_activity || data.recent_activity.length === 0) && (
                <tr><td colSpan={4} className="text-center text-muted small py-3">No recent activity.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

const PRIVILEGED_DASHBOARD_PERMS = [
  "view_employee",
  "manage_users",
  "manage_company_settings",
  "view_payroll",
  "manage_attendance",
  "manage_leave",
  "approve_leave",
  "manage_recruitment",
  "manage_performance",
];

export const CompanyDashboardPage: React.FC = () => {
  const { hasModule, hasPermission } = useAuth();
  const isPrivileged = PRIVILEGED_DASHBOARD_PERMS.some((p) => hasPermission(p));
  if (!isPrivileged) {
    return <EssDashboardPage />;
  }
  if (hasModule("REPORTS")) {
    return <HRReportsPage />;
  }
  return <BasicCompanyOverview />;
};
