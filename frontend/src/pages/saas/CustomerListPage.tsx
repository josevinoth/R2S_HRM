import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Plus, Search } from "lucide-react";
import api from "../../services/api";
import { TenantInfo } from "../../types";
import { StatusBadge } from "../../components/StatusBadge";

export const CustomerListPage: React.FC = () => {
  const [tenants, setTenants] = useState<TenantInfo[]>([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(true);

  const loadTenants = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get("/saas/tenants/", {
        params: { search: search || undefined, status: statusFilter || undefined, page },
      });
      setTenants(res.data.results || []);
      setTotalPages(res.data.total_pages || 1);
    } finally {
      setLoading(false);
    }
  }, [search, statusFilter, page]);

  useEffect(() => {
    loadTenants();
  }, [loadTenants]);

  const handleAction = async (id: number, action: "activate" | "suspend") => {
    await api.post(`/saas/tenants/${id}/${action}/`);
    loadTenants();
  };

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">Customer Companies</h4>
          <p className="text-muted small mb-0">Manage multi-tenant customer organizations</p>
        </div>
        <Link to="/saas/customers/new" className="btn btn-primary d-flex align-items-center gap-2">
          <Plus size={18} /> Register Customer
        </Link>
      </div>

      <div className="r2s-card p-3 mb-3">
        <div className="row g-2">
          <div className="col-md-6">
            <div className="input-group">
              <span className="input-group-text bg-white"><Search size={16} /></span>
              <input
                type="text"
                className="form-control"
                placeholder="Search by company name, code, or email..."
                value={search}
                onChange={(e) => { setSearch(e.target.value); setPage(1); }}
              />
            </div>
          </div>
          <div className="col-md-3">
            <select
              className="form-select"
              value={statusFilter}
              onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}
            >
              <option value="">All Statuses</option>
              <option value="Active">Active</option>
              <option value="Pending">Pending</option>
              <option value="Suspended">Suspended</option>
              <option value="Inactive">Inactive</option>
            </select>
          </div>
        </div>
      </div>

      <div className="r2s-card overflow-hidden">
        <div className="table-responsive">
          <table className="table table-hover align-middle mb-0">
            <thead className="table-light">
              <tr>
                <th>Code</th>
                <th>Company Name</th>
                <th>Plan</th>
                <th>Employees</th>
                <th>Status</th>
                <th className="text-end">Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={6} className="text-center py-4">Loading...</td></tr>
              ) : tenants.length === 0 ? (
                <tr><td colSpan={6} className="text-center text-muted py-4">No companies found.</td></tr>
              ) : (
                tenants.map((t) => (
                  <tr key={t.id}>
                    <td className="fw-semibold small">{t.tenant_code}</td>
                    <td>
                      <Link to={`/saas/customers/${t.id}`} className="fw-semibold text-decoration-none">
                        {t.company_name}
                      </Link>
                      <div className="small text-muted">{t.company_email}</div>
                    </td>
                    <td className="small">
                      {t.active_subscription ? (
                        <span>{t.active_subscription.plan_name} ({t.active_subscription.billing_cycle})</span>
                      ) : "—"}
                    </td>
                    <td className="small">{t.employee_count ?? 0} / {t.employee_limit}</td>
                    <td><StatusBadge status={t.status} /></td>
                    <td className="text-end">
                      <div className="btn-group btn-group-sm">
                        <Link to={`/saas/customers/${t.id}`} className="btn btn-outline-secondary">View</Link>
                        {t.status !== "Active" ? (
                          <button onClick={() => handleAction(t.id, "activate")} className="btn btn-outline-success">
                            Activate
                          </button>
                        ) : (
                          <button onClick={() => handleAction(t.id, "suspend")} className="btn btn-outline-danger">
                            Suspend
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        {totalPages > 1 && (
          <div className="p-3 border-top d-flex justify-content-end gap-2">
            <button disabled={page <= 1} onClick={() => setPage(page - 1)} className="btn btn-sm btn-outline-secondary">
              Previous
            </button>
            <span className="align-self-center small text-muted">Page {page} of {totalPages}</span>
            <button disabled={page >= totalPages} onClick={() => setPage(page + 1)} className="btn btn-sm btn-outline-secondary">
              Next
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
