import React, { useCallback, useEffect, useState } from "react";
import { Pencil, Trash2 } from "lucide-react";
import api from "../../services/api";
import { useAuth } from "../../contexts/AuthContext";
import { StatusBadge } from "../../components/StatusBadge";
import { PhoneInput } from "../../components/PhoneInput";

export const SaasUsersPage: React.FC = () => {
  const { user: currentUser } = useAuth();
  const [users, setUsers] = useState<any[]>([]);
  const [search, setSearch] = useState("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [editingUser, setEditingUser] = useState<any | null>(null);
  const [editForm, setEditForm] = useState({
    first_name: "",
    last_name: "",
    email: "",
    phone: "",
    status: "Active",
    password: "",
  });

  const loadUsers = useCallback(() => {
    api.get("/saas/users/", { params: { search: search || undefined } }).then((res) => setUsers(res.data.results || []));
  }, [search]);

  useEffect(() => {
    loadUsers();
  }, [loadUsers]);

  const startEdit = (u: any) => {
    setMsg("");
    setErr("");
    setEditingUser(u);
    setEditForm({
      first_name: u.first_name || "",
      last_name: u.last_name || "",
      email: u.email || "",
      phone: u.phone || "",
      status: u.status || "Active",
      password: "",
    });
  };

  const handleSaveEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingUser) return;
    setMsg("");
    setErr("");
    try {
      const payload: any = {
        first_name: editForm.first_name,
        last_name: editForm.last_name,
        email: editForm.email,
        phone: editForm.phone,
        status: editForm.status,
      };
      if (editForm.password.trim()) payload.password = editForm.password.trim();
      await api.patch(`/saas/users/${editingUser.id}/`, payload);
      setMsg(`Updated ${editForm.email}.`);
      setEditingUser(null);
      loadUsers();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to update user.");
    }
  };

  const handleRemove = async (u: any) => {
    if (!window.confirm(`Permanently remove user ${u.full_name} (${u.email}) from the platform?`)) {
      return;
    }
    setMsg("");
    setErr("");
    try {
      const res = await api.delete(`/saas/users/${u.id}/`);
      setMsg(res.data.message || `Removed ${u.email}.`);
      if (editingUser?.id === u.id) setEditingUser(null);
      loadUsers();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to remove user.");
    }
  };

  return (
    <div>
      <h4 className="fw-bold mb-1">Platform User Directory</h4>
      <p className="text-muted small mb-4">All Super Admins and Tenant Users across R2S HRMS Cloud</p>
      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}
      <div className="r2s-card p-3 mb-3">
        <input
          className="form-control"
          placeholder="Search by email..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      {editingUser && (
        <form onSubmit={handleSaveEdit} autoComplete="off" className="r2s-card p-3 mb-3">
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
            <div className="col-md-3">
              <label className="form-label small mb-1">Email *</label>
              <input type="email" className="form-control form-control-sm" required value={editForm.email} onChange={(e) => setEditForm({ ...editForm, email: e.target.value })} />
            </div>
            <div className="col-md-2">
              <label className="form-label small mb-1">Phone</label>
              <PhoneInput size="sm" value={editForm.phone} onChange={(v) => setEditForm({ ...editForm, phone: v })} />
            </div>
            <div className="col-md-3">
              <label className="form-label small mb-1">Status</label>
              <select className="form-select form-select-sm" value={editForm.status} onChange={(e) => setEditForm({ ...editForm, status: e.target.value })} disabled={currentUser?.id === editingUser.id}>
                <option value="Active">Active</option>
                <option value="Pending">Pending</option>
                <option value="Suspended">Suspended</option>
                <option value="Inactive">Inactive</option>
              </select>
            </div>
            <div className="col-md-4">
              <label className="form-label small mb-1">Reset Password (optional)</label>
              <input type="password" autoComplete="new-password" minLength={8} className="form-control form-control-sm" placeholder="Leave blank to keep unchanged" value={editForm.password} onChange={(e) => setEditForm({ ...editForm, password: e.target.value })} />
            </div>
            <div className="col-md-4 d-flex gap-2">
              <button type="submit" className="btn btn-sm btn-primary">Save Changes</button>
              <button type="button" className="btn btn-sm btn-outline-secondary" onClick={() => setEditingUser(null)}>Cancel</button>
            </div>
          </div>
        </form>
      )}

      <div className="r2s-card overflow-hidden">
        <div className="table-responsive">
          <table className="table table-hover align-middle mb-0">
            <thead className="table-light">
              <tr><th>Name</th><th>Email</th><th>Phone</th><th>Type</th><th>Companies</th><th>Status</th><th className="text-end">Actions</th></tr>
            </thead>
            <tbody>
              {users.map((u) => {
                const isSelf = currentUser?.id === u.id;
                return (
                  <tr key={u.id}>
                    <td className="small fw-medium">{u.full_name}</td>
                    <td className="small">{u.email}</td>
                    <td className="small text-muted">{u.phone || "—"}</td>
                    <td className="small">{u.is_super_admin ? "Super Admin" : "Tenant User"}</td>
                    <td className="small">{(u.tenants || []).map((t: any) => t.tenant__company_name).join(", ") || "Platform"}</td>
                    <td><StatusBadge status={u.status} /></td>
                    <td className="text-end">
                      <div className="d-inline-flex gap-1">
                        <button type="button" className="btn btn-sm btn-outline-primary py-0 px-2 d-inline-flex align-items-center gap-1" onClick={() => startEdit(u)}>
                          <Pencil size={12} /> Edit
                        </button>
                        {!isSelf && (
                          <button type="button" className="btn btn-sm btn-outline-danger py-0 px-2 d-inline-flex align-items-center gap-1" onClick={() => handleRemove(u)}>
                            <Trash2 size={12} /> Remove
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
