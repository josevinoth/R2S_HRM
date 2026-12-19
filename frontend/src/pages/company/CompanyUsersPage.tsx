import React, { useEffect, useState } from "react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";

export const CompanyUsersPage: React.FC = () => {
  const [users, setUsers] = useState<any[]>([]);
  const [roles, setRoles] = useState<any[]>([]);
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({ email: "", first_name: "", last_name: "", role_id: "", password: "" });

  const load = () => {
    api.get("/company/users/").then((res) => setUsers(res.data.results || []));
    api.get("/company/roles/").then((res) => {
      const r = res.data.results || [];
      setRoles(r);
      if (r.length && !form.role_id) setForm((f) => ({ ...f, role_id: String(r[0].id) }));
    });
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/company/users/", { ...form, role_id: Number(form.role_id) });
    setShowAdd(false);
    setForm({ email: "", first_name: "", last_name: "", role_id: String(roles[0]?.id || ""), password: "" });
    load();
  };

  return (
    <div>
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h4 className="fw-bold mb-1">Company Users</h4>
          <p className="text-muted small mb-0">Manage users and role assignments in your company</p>
        </div>
        <button onClick={() => setShowAdd(!showAdd)} className="btn btn-primary">
          {showAdd ? "Close" : "+ Invite User"}
        </button>
      </div>

      {showAdd && (
        <form onSubmit={handleCreate} className="r2s-card p-4 mb-4">
          <div className="row g-3">
            <div className="col-md-4">
              <label className="form-label small fw-medium">First Name *</label>
              <input className="form-control" required value={form.first_name} onChange={(e) => setForm({ ...form, first_name: e.target.value })} />
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-medium">Last Name</label>
              <input className="form-control" value={form.last_name} onChange={(e) => setForm({ ...form, last_name: e.target.value })} />
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-medium">Email *</label>
              <input type="email" className="form-control" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            </div>
            <div className="col-md-6">
              <label className="form-label small fw-medium">Role *</label>
              <select className="form-select" value={form.role_id} onChange={(e) => setForm({ ...form, role_id: e.target.value })}>
                {roles.map((r) => (
                  <option key={r.id} value={r.id}>{r.name}</option>
                ))}
              </select>
            </div>
            <div className="col-md-6">
              <label className="form-label small fw-medium">Initial Password (optional)</label>
              <input type="password" className="form-control" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
            </div>
          </div>
          <button type="submit" className="btn btn-primary mt-3">Create User</button>
        </form>
      )}

      <div className="r2s-card overflow-hidden">
        <div className="table-responsive">
          <table className="table table-hover align-middle mb-0">
            <thead className="table-light">
              <tr><th>Name</th><th>Email</th><th>Roles</th><th>Status</th></tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="small fw-medium">{u.full_name}</td>
                  <td className="small">{u.email}</td>
                  <td className="small">{(u.roles || []).map((r: any) => r.role__name).join(", ")}</td>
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
