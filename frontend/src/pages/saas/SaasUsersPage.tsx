import React, { useEffect, useState } from "react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";

export const SaasUsersPage: React.FC = () => {
  const [users, setUsers] = useState<any[]>([]);
  const [search, setSearch] = useState("");

  useEffect(() => {
    api.get("/saas/users/", { params: { search: search || undefined } }).then((res) => setUsers(res.data.results || []));
  }, [search]);

  return (
    <div>
      <h4 className="fw-bold mb-1">Platform User Directory</h4>
      <p className="text-muted small mb-4">All Super Admins and Tenant Users across R2S HRMS Cloud (read-only; managed by each Company Admin)</p>
      <div className="r2s-card p-3 mb-3">
        <input
          className="form-control"
          placeholder="Search by email..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>
      <div className="r2s-card overflow-hidden">
        <div className="table-responsive">
          <table className="table table-hover align-middle mb-0">
            <thead className="table-light">
              <tr><th>Name</th><th>Email</th><th>Type</th><th>Companies</th><th>Status</th></tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="small fw-medium">{u.full_name}</td>
                  <td className="small">{u.email}</td>
                  <td className="small">{u.is_super_admin ? "Super Admin" : "Tenant User"}</td>
                  <td className="small">{(u.tenants || []).map((t: any) => t.tenant__company_name).join(", ") || "Platform"}</td>
                  <td><StatusBadge status={u.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
