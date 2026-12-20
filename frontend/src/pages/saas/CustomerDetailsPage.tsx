import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Pencil, Trash2 } from "lucide-react";
import api from "../../services/api";
import { TenantInfo } from "../../types";
import { StatusBadge } from "../../components/StatusBadge";
import { PhoneInput } from "../../components/PhoneInput";

export const CustomerDetailsPage: React.FC = () => {
  const { id } = useParams();
  const [tenant, setTenant] = useState<TenantInfo | null>(null);
  const [plans, setPlans] = useState<any[]>([]);
  const [users, setUsers] = useState<any[]>([]);
  const [availableRoles, setAvailableRoles] = useState<any[]>([]);
  const [activity, setActivity] = useState<any[]>([]);
  const [tab, setTab] = useState<"info" | "subscription" | "users" | "modules" | "activity">("info");
  const [newUser, setNewUser] = useState({ first_name: "", last_name: "", email: "", phone: "", password: "", role_code: "COMPANY_ADMIN" });
  const [editingUser, setEditingUser] = useState<any | null>(null);
  const [editForm, setEditForm] = useState({
    first_name: "",
    last_name: "",
    email: "",
    phone: "",
    status: "Active",
    role_id: "",
    password: "",
  });
  const [userMsg, setUserMsg] = useState("");
  const [userErr, setUserErr] = useState("");
  const [planForm, setPlanForm] = useState({ subscription_plan_id: "", billing_cycle: "Monthly", employee_limit: "" });
  const [subMsg, setSubMsg] = useState("");
  const [subErr, setSubErr] = useState("");

  const loadUsers = () => {
    api.get(`/saas/tenants/${id}/users/`).then((res) => {
      setUsers(res.data.results || []);
      setAvailableRoles(res.data.available_roles || []);
    });
  };

  const loadTenant = () => {
    api.get(`/saas/tenants/${id}/`).then((res) => {
      setTenant(res.data);
      setPlanForm((prev) => ({
        ...prev,
        employee_limit: String(res.data.employee_limit || 50),
      }));
    });
  };

  useEffect(() => {
    loadTenant();
    loadUsers();
    api.get("/saas/plans/").then((res) => setPlans(res.data.results || []));
    api.get(`/saas/tenants/${id}/activity/`).then((res) => setActivity(res.data.results || []));
  }, [id]);

  const handleChangePlan = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubMsg("");
    setSubErr("");
    try {
      const res = await api.post(`/saas/tenants/${id}/change-plan/`, {
        subscription_plan_id: Number(planForm.subscription_plan_id),
        billing_cycle: planForm.billing_cycle,
        employee_limit: planForm.employee_limit ? Number(planForm.employee_limit) : undefined,
      });
      setTenant(res.data.tenant);
      setSubMsg(`Subscription updated to ${res.data.tenant.active_subscription?.plan_name}.`);
      api.get(`/saas/tenants/${id}/activity/`).then((r) => setActivity(r.data.results || []));
    } catch (err: any) {
      setSubErr(err.response?.data?.error?.message || "Failed to update subscription plan.");
    }
  };

  const handleAddCompanyAdmin = async (e: React.FormEvent) => {
    e.preventDefault();
    setUserMsg("");
    setUserErr("");
    try {
      const res = await api.post(`/saas/tenants/${id}/users/`, newUser);
      setUserMsg(`User ${res.data.email} added (${res.data.status}).`);
      setNewUser({ first_name: "", last_name: "", email: "", phone: "", password: "", role_code: "COMPANY_ADMIN" });
      loadUsers();
    } catch (err: any) {
      setUserErr(err.response?.data?.error?.message || "Failed to add user.");
    }
  };

  const startEditUser = (u: any) => {
    setUserMsg("");
    setUserErr("");
    setEditingUser(u);
    setEditForm({
      first_name: u.first_name || "",
      last_name: u.last_name || "",
      email: u.email || "",
      phone: u.phone || "",
      status: u.status || "Active",
      role_id: u.role_id ? String(u.role_id) : "",
      password: "",
    });
  };

  const handleSaveEditUser = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingUser) return;
    setUserMsg("");
    setUserErr("");
    try {
      const payload: any = {
        first_name: editForm.first_name,
        last_name: editForm.last_name,
        email: editForm.email,
        phone: editForm.phone,
        status: editForm.status,
      };
      if (editForm.role_id) payload.role_id = Number(editForm.role_id);
      if (editForm.password.trim()) payload.password = editForm.password.trim();

      await api.patch(`/saas/tenants/${id}/users/${editingUser.id}/`, payload);
      setUserMsg(`Updated ${editForm.email} successfully.`);
      setEditingUser(null);
      loadUsers();
    } catch (err: any) {
      setUserErr(err.response?.data?.error?.message || "Failed to update user.");
    }
  };

  const handleRemoveUser = async (u: any) => {
    if (!window.confirm(`Remove ${u.full_name} (${u.email}) from ${tenant?.company_name}? Directory employee data will be preserved.`)) {
      return;
    }
    setUserMsg("");
    setUserErr("");
    try {
      const res = await api.delete(`/saas/tenants/${id}/users/${u.id}/`);
      setUserMsg(res.data.message || `Removed ${u.email}.`);
      if (editingUser?.id === u.id) setEditingUser(null);
      loadUsers();
    } catch (err: any) {
      setUserErr(err.response?.data?.error?.message || "Failed to remove user.");
    }
  };

  if (!tenant) return <div className="text-center py-5"><div className="spinner-border text-primary" /></div>;

  return (
    <div>
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div className="d-flex align-items-center gap-3">
          {tenant.company_logo && (
            <img
              src={tenant.company_logo}
              alt={tenant.company_name}
              className="rounded-3 border bg-white p-1"
              style={{ width: 56, height: 56, objectFit: "contain" }}
            />
          )}
          <div>
            <h4 className="fw-bold mb-1">{tenant.company_name}</h4>
            <span className="text-muted small me-2">{tenant.tenant_code}</span>
            <StatusBadge status={tenant.status} />
          </div>
        </div>
      </div>

      <ul className="nav nav-tabs mb-3">
        {[
          { key: "info", label: "Company Information" },
          { key: "subscription", label: "Subscription" },
          { key: "users", label: "Users" },
          { key: "modules", label: "Enabled Modules" },
          { key: "activity", label: "Activity History" },
        ].map((t) => (
          <li className="nav-item" key={t.key}>
            <button
              className={`nav-link ${tab === t.key ? "active fw-semibold" : ""}`}
              onClick={() => setTab(t.key as any)}
            >
              {t.label}
            </button>
          </li>
        ))}
      </ul>

      <div className="r2s-card p-4">
        {tab === "info" && (
          <div className="row g-3 small">
            <div className="col-md-6"><strong>Legal Name:</strong> {tenant.legal_company_name || "—"}</div>
            <div className="col-md-6"><strong>Email:</strong> {tenant.company_email}</div>
            <div className="col-md-6"><strong>Phone:</strong> {tenant.company_phone || "—"}</div>
            <div className="col-md-6"><strong>Location:</strong> {[tenant.city, tenant.state, tenant.country].filter(Boolean).join(", ")}</div>
            <div className="col-md-6"><strong>Timezone:</strong> {tenant.timezone}</div>
            <div className="col-md-6"><strong>Currency:</strong> {tenant.currency}</div>
            <div className="col-md-6"><strong>Employee Limit:</strong> {tenant.employee_limit}</div>
            <div className="col-md-6"><strong>Registered Employees:</strong> {tenant.employee_count ?? 0}</div>
          </div>
        )}

        {tab === "subscription" && (
          <div>
            {subMsg && <div className="alert alert-success py-2 small">{subMsg}</div>}
            {subErr && <div className="alert alert-danger py-2 small">{subErr}</div>}

            {tenant.active_subscription ? (
              <div className="row g-3 small mb-4 pb-3 border-bottom">
                <div className="col-md-4"><strong>Plan:</strong> {tenant.active_subscription.plan_name}</div>
                <div className="col-md-4"><strong>Cycle:</strong> {tenant.active_subscription.billing_cycle}</div>
                <div className="col-md-4"><strong>Status:</strong> <StatusBadge status={tenant.active_subscription.subscription_status} /></div>
                <div className="col-md-4"><strong>Monthly Amount:</strong> ₹{tenant.active_subscription.monthly_amount}</div>
                <div className="col-md-4"><strong>Annual Amount:</strong> ₹{tenant.active_subscription.annual_amount}</div>
                <div className="col-md-4"><strong>End Date:</strong> {tenant.active_subscription.end_date}</div>
              </div>
            ) : <div className="text-muted small mb-3">No active subscription.</div>}

            <h6 className="fw-bold mb-2">Upgrade / Switch Subscription Plan</h6>
            <form onSubmit={handleChangePlan} className="row g-2 align-items-end">
              <div className="col-md-4">
                <label className="form-label small mb-1">Target Plan</label>
                <select
                  className="form-select form-select-sm"
                  required
                  value={planForm.subscription_plan_id}
                  onChange={(e) => setPlanForm({ ...planForm, subscription_plan_id: e.target.value })}
                >
                  <option value="">Select Plan...</option>
                  {plans.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.plan_name} (₹{p.monthly_price_per_employee}/emp/mo)
                    </option>
                  ))}
                </select>
              </div>
              <div className="col-md-3">
                <label className="form-label small mb-1">Billing Cycle</label>
                <select
                  className="form-select form-select-sm"
                  value={planForm.billing_cycle}
                  onChange={(e) => setPlanForm({ ...planForm, billing_cycle: e.target.value })}
                >
                  <option value="Monthly">Monthly</option>
                  <option value="Annual">Annual</option>
                </select>
              </div>
              <div className="col-md-3">
                <label className="form-label small mb-1">Employee Capacity</label>
                <input
                  type="number"
                  min={1}
                  className="form-control form-control-sm"
                  value={planForm.employee_limit}
                  onChange={(e) => setPlanForm({ ...planForm, employee_limit: e.target.value })}
                />
              </div>
              <div className="col-md-2">
                <button type="submit" className="btn btn-sm btn-primary w-100">Apply Plan</button>
              </div>
            </form>
          </div>
        )}

        {tab === "users" && (
          <div>
            {userMsg && <div className="alert alert-success py-2 small">{userMsg}</div>}
            {userErr && <div className="alert alert-danger py-2 small">{userErr}</div>}
            <form onSubmit={handleAddCompanyAdmin} autoComplete="off" className="row g-2 mb-4 pb-3 border-bottom align-items-end">
              <div className="col-md-2">
                <label className="form-label small mb-1">First Name *</label>
                <input className="form-control form-control-sm" autoComplete="off" placeholder="First Name *" required value={newUser.first_name} onChange={(e) => setNewUser({ ...newUser, first_name: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small mb-1">Last Name</label>
                <input className="form-control form-control-sm" autoComplete="off" placeholder="Last Name" value={newUser.last_name} onChange={(e) => setNewUser({ ...newUser, last_name: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small mb-1">Email *</label>
                <input type="email" name="new_tenant_user_email" autoComplete="off" className="form-control form-control-sm" placeholder="admin@company.com" required value={newUser.email} onChange={(e) => setNewUser({ ...newUser, email: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small mb-1">Role</label>
                <select className="form-select form-select-sm" value={newUser.role_code} onChange={(e) => setNewUser({ ...newUser, role_code: e.target.value })}>
                  {availableRoles.length > 0 ? (
                    availableRoles.map((r) => (
                      <option key={r.code} value={r.code}>{r.name}</option>
                    ))
                  ) : (
                    <option value="COMPANY_ADMIN">Company Admin</option>
                  )}
                </select>
              </div>
              <div className="col-md-2">
                <label className="form-label small mb-1">Initial Password *</label>
                <input type="password" name="new_tenant_user_pwd" autoComplete="new-password" className="form-control form-control-sm" placeholder="Min 8 chars *" required minLength={8} value={newUser.password} onChange={(e) => setNewUser({ ...newUser, password: e.target.value })} />
              </div>
              <div className="col-md-2">
                <button type="submit" className="btn btn-sm btn-primary w-100">+ Add User</button>
              </div>
            </form>

            {editingUser && (
              <form onSubmit={handleSaveEditUser} autoComplete="off" className="border rounded-3 p-3 mb-4 bg-light-subtle">
                <div className="d-flex justify-content-between align-items-center mb-2">
                  <h6 className="fw-bold mb-0 small text-primary">Edit User: {editingUser.email}</h6>
                  <button type="button" className="btn btn-sm btn-link text-muted p-0" onClick={() => setEditingUser(null)}>Cancel</button>
                </div>
                <div className="row g-2 align-items-end">
                  <div className="col-md-2">
                    <label className="form-label small mb-1">First Name *</label>
                    <input className="form-control form-control-sm" required value={editForm.first_name} onChange={(e) => setEditForm({ ...editForm, first_name: e.target.value })} />
                  </div>
                  <div className="col-md-2">
                    <label className="form-label small mb-1">Last Name</label>
                    <input className="form-control form-control-sm" value={editForm.last_name} onChange={(e) => setEditForm({ ...editForm, last_name: e.target.value })} />
                  </div>
                  <div className="col-md-2">
                    <label className="form-label small mb-1">Email *</label>
                    <input type="email" className="form-control form-control-sm" required value={editForm.email} onChange={(e) => setEditForm({ ...editForm, email: e.target.value })} />
                  </div>
                  <div className="col-md-2">
                    <label className="form-label small mb-1">Phone</label>
                    <PhoneInput size="sm" value={editForm.phone} onChange={(v) => setEditForm({ ...editForm, phone: v })} />
                  </div>
                  <div className="col-md-2">
                    <label className="form-label small mb-1">Role</label>
                    <select className="form-select form-select-sm" value={editForm.role_id} onChange={(e) => setEditForm({ ...editForm, role_id: e.target.value })}>
                      <option value="">Keep current</option>
                      {availableRoles.map((r) => (
                        <option key={r.id} value={r.id}>{r.name}</option>
                      ))}
                    </select>
                  </div>
                  <div className="col-md-2">
                    <label className="form-label small mb-1">Status</label>
                    <select className="form-select form-select-sm" value={editForm.status} onChange={(e) => setEditForm({ ...editForm, status: e.target.value })}>
                      <option value="Active">Active</option>
                      <option value="Pending">Pending</option>
                      <option value="Suspended">Suspended</option>
                      <option value="Inactive">Inactive</option>
                    </select>
                  </div>
                  <div className="col-md-3">
                    <label className="form-label small mb-1">Reset Password (optional)</label>
                    <input type="password" autoComplete="new-password" minLength={8} className="form-control form-control-sm" placeholder="Leave blank to keep unchanged" value={editForm.password} onChange={(e) => setEditForm({ ...editForm, password: e.target.value })} />
                  </div>
                  <div className="col-md-3 d-flex gap-2">
                    <button type="submit" className="btn btn-sm btn-primary">Save Changes</button>
                    <button type="button" className="btn btn-sm btn-outline-secondary" onClick={() => setEditingUser(null)}>Cancel</button>
                  </div>
                </div>
              </form>
            )}

            <div className="table-responsive">
              <table className="table table-sm align-middle mb-0">
                <thead className="table-light">
                  <tr>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Phone</th>
                    <th>Roles</th>
                    <th>Status</th>
                    <th className="text-end">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td>{u.full_name}</td>
                      <td>{u.email}</td>
                      <td className="small text-muted">{u.phone || "—"}</td>
                      <td>{(u.roles || []).join(", ")}</td>
                      <td><StatusBadge status={u.status} /></td>
                      <td className="text-end">
                        <div className="d-inline-flex gap-1">
                          <button
                            type="button"
                            title="Edit user"
                            className="btn btn-sm btn-outline-primary py-0 px-2 d-inline-flex align-items-center gap-1"
                            onClick={() => startEditUser(u)}
                          >
                            <Pencil size={12} /> Edit
                          </button>
                          <button
                            type="button"
                            title="Remove user from company"
                            className="btn btn-sm btn-outline-danger py-0 px-2 d-inline-flex align-items-center gap-1"
                            onClick={() => handleRemoveUser(u)}
                          >
                            <Trash2 size={12} /> Remove
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {tab === "modules" && (
          <div className="d-flex flex-wrap gap-2">
            {(tenant.active_subscription?.enabled_modules || []).map((m) => (
              <span key={m} className="badge bg-primary-subtle text-primary px-3 py-2">{m}</span>
            ))}
          </div>
        )}

        {tab === "activity" && (
          <table className="table table-sm mb-0">
            <thead className="table-light">
              <tr><th>Action</th><th>Module</th><th>User</th><th>Timestamp</th></tr>
            </thead>
            <tbody>
              {activity.map((a) => (
                <tr key={a.id}>
                  <td className="small fw-medium">{a.action}</td>
                  <td className="small">{a.module}</td>
                  <td className="small">{a.user_email}</td>
                  <td className="small text-muted">{new Date(a.timestamp).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};
