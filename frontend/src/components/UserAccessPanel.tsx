import React, { useCallback, useEffect, useState } from "react";
import { Pencil, ShieldAlert, ShieldCheck, Trash2, UserPlus } from "lucide-react";
import api from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { StatusBadge } from "./StatusBadge";
import { PhoneInput } from "./PhoneInput";

interface UserAccessPanelProps {
  onAccessUpdated?: () => void;
}

export const UserAccessPanel: React.FC<UserAccessPanelProps> = ({ onAccessUpdated }) => {
  const { user: currentUser } = useAuth();
  const [users, setUsers] = useState<any[]>([]);
  const [roles, setRoles] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [showAdd, setShowAdd] = useState(false);
  const [editingUser, setEditingUser] = useState<any | null>(null);
  const [editForm, setEditForm] = useState({
    first_name: "",
    last_name: "",
    email: "",
    phone: "",
    role_id: "",
    status: "Active",
    password: "",
  });
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [inviteUrl, setInviteUrl] = useState("");

  const [form, setForm] = useState({
    employee_id: "",
    email: "",
    first_name: "",
    last_name: "",
    phone: "",
    role_id: "",
    password: "",
  });

  const load = useCallback(async () => {
    try {
      const [uRes, rRes, eRes] = await Promise.all([
        api.get("/company/users/"),
        api.get("/company/roles/"),
        api.get("/company/hr/employees/"),
      ]);
      setUsers(uRes.data.results || []);
      const roleList = rRes.data.results || [];
      setRoles(roleList);
      setEmployees(eRes.data.results || []);
      setForm((prev) => {
        if (prev.role_id || roleList.length === 0) return prev;
        const empRole = roleList.find((r: any) => r.code === "EMPLOYEE") || roleList[0];
        return { ...prev, role_id: String(empRole.id) };
      });
    } catch {
      setErr("Failed to load user accounts.");
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleSelectEmployee = (empIdStr: string) => {
    if (!empIdStr) {
      setForm((prev) => ({ ...prev, employee_id: "", first_name: "", last_name: "", email: "", phone: "" }));
      return;
    }
    const emp = employees.find((e) => String(e.id) === empIdStr);
    if (!emp) return;
    const empRole = roles.find((r) => r.code === "EMPLOYEE");
    setForm((prev) => ({
      ...prev,
      employee_id: empIdStr,
      first_name: emp.first_name || "",
      last_name: emp.last_name || "",
      email: emp.email || "",
      phone: emp.phone || "",
      role_id: empRole ? String(empRole.id) : prev.role_id,
    }));
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    setInviteUrl("");
    try {
      const res = await api.post("/company/users/", {
        employee_id: form.employee_id ? Number(form.employee_id) : null,
        email: form.email,
        first_name: form.first_name,
        last_name: form.last_name,
        phone: form.phone,
        role_id: Number(form.role_id),
        password: form.password,
      });
      setMsg(`User access created for ${res.data.user.email} (${res.data.user.status}).`);
      if (res.data.user.activation_url) {
        setInviteUrl(`${window.location.origin}${res.data.user.activation_url}`);
      }
      setShowAdd(false);
      setForm((prev) => ({
        ...prev,
        employee_id: "",
        email: "",
        first_name: "",
        last_name: "",
        phone: "",
        password: "",
      }));
      await load();
      onAccessUpdated?.();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to create user account.");
    }
  };

  const toggleAccessStatus = async (u: any) => {
    setMsg("");
    setErr("");
    const nextStatus = u.status === "Active" || u.status === "Pending" ? "Suspended" : "Active";
    try {
      await api.patch(`/company/users/${u.id}/`, { status: nextStatus });
      setMsg(
        nextStatus === "Suspended"
          ? `Disabled portal access for ${u.email}. Active sessions have been revoked.`
          : `Restored portal access for ${u.email}.`
      );
      await load();
      onAccessUpdated?.();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to update user status.");
    }
  };

  const startEditUser = (u: any) => {
    setMsg("");
    setErr("");
    setShowAdd(false);
    setEditingUser(u);
    const currentRoleId = u.roles?.[0]?.role__id;
    setEditForm({
      first_name: u.first_name || "",
      last_name: u.last_name || "",
      email: u.email || "",
      phone: u.phone || "",
      role_id: currentRoleId ? String(currentRoleId) : roles[0] ? String(roles[0].id) : "",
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
      if (editForm.role_id) payload.role_id = Number(editForm.role_id);
      if (editForm.password.trim()) payload.password = editForm.password.trim();

      await api.patch(`/company/users/${editingUser.id}/`, payload);
      setMsg(`Updated user ${editForm.email} successfully.`);
      setEditingUser(null);
      await load();
      onAccessUpdated?.();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to update user.");
    }
  };

  const handleRemoveUser = async (u: any) => {
    if (!window.confirm(`Remove portal access for ${u.full_name} (${u.email})? Linked directory employee record will remain intact.`)) {
      return;
    }
    setMsg("");
    setErr("");
    try {
      const res = await api.delete(`/company/users/${u.id}/`);
      setMsg(res.data.message || `Removed ${u.email}.`);
      if (editingUser?.id === u.id) setEditingUser(null);
      await load();
      onAccessUpdated?.();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to remove user.");
    }
  };

  const eligibleEmployees = employees.filter(
    (e) => !["Terminated", "Inactive"].includes(e.employment_status)
  );

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
        <div>
          <h6 className="fw-bold mb-0">Portal User Accounts &amp; Access Control</h6>
          <p className="text-muted small mb-0">
            Pull employees from the directory to grant login access, assign roles, or disable access upon resignation/termination
          </p>
        </div>
        <button onClick={() => setShowAdd(!showAdd)} className="btn btn-sm btn-primary d-flex align-items-center gap-1">
          <UserPlus size={15} /> {showAdd ? "Close" : "+ Grant / Invite User"}
        </button>
      </div>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {inviteUrl && (
        <div className="alert alert-info py-2 small">
          Activation Link (copy &amp; share): <code className="user-select-all">{inviteUrl}</code>
        </div>
      )}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      {showAdd && (
        <form onSubmit={handleCreate} className="r2s-card p-4 mb-4">
          <div className="row g-3">
            <div className="col-12">
              <label className="form-label small fw-semibold text-primary">
                Pull Employee Details from Employee Directory (Optional)
              </label>
              <select
                className="form-select form-select-sm"
                value={form.employee_id}
                onChange={(e) => handleSelectEmployee(e.target.value)}
              >
                <option value="">-- Enter manually or select an employee from directory --</option>
                {eligibleEmployees.map((emp) => (
                  <option key={emp.id} value={emp.id}>
                    {emp.employee_code} · {emp.full_name} ({emp.email})
                    {emp.has_ess_account ? " [Linked]" : " [No Login Yet]"}
                  </option>
                ))}
              </select>
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-medium">First Name *</label>
              <input
                className="form-control form-control-sm"
                required
                value={form.first_name}
                onChange={(e) => setForm({ ...form, first_name: e.target.value })}
              />
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-medium">Last Name</label>
              <input
                className="form-control form-control-sm"
                value={form.last_name}
                onChange={(e) => setForm({ ...form, last_name: e.target.value })}
              />
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-medium">Email *</label>
              <input
                type="email"
                className="form-control form-control-sm"
                required
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
              />
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-medium">Phone</label>
              <PhoneInput size="sm" value={form.phone} onChange={(v) => setForm({ ...form, phone: v })} />
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-medium">Role *</label>
              <select
                className="form-select form-select-sm"
                value={form.role_id}
                onChange={(e) => setForm({ ...form, role_id: e.target.value })}
              >
                {roles.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-medium">Initial Password (optional — blank sends activation link)</label>
              <input
                type="password"
                autoComplete="new-password"
                minLength={8}
                className="form-control form-control-sm"
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
              />
            </div>
          </div>
          <button type="submit" className="btn btn-sm btn-primary mt-3">
            Save User Access
          </button>
        </form>
      )}

      {editingUser && (
        <form onSubmit={handleSaveEdit} autoComplete="off" className="r2s-card p-4 mb-4 border-primary">
          <div className="d-flex justify-content-between align-items-center mb-3">
            <h6 className="fw-bold mb-0 text-primary">Edit User: {editingUser.email}</h6>
            <button type="button" className="btn btn-sm btn-link text-muted p-0" onClick={() => setEditingUser(null)}>
              Cancel
            </button>
          </div>
          <div className="row g-3">
            <div className="col-md-4">
              <label className="form-label small fw-medium">First Name *</label>
              <input className="form-control form-control-sm" required value={editForm.first_name} onChange={(e) => setEditForm({ ...editForm, first_name: e.target.value })} />
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-medium">Last Name</label>
              <input className="form-control form-control-sm" value={editForm.last_name} onChange={(e) => setEditForm({ ...editForm, last_name: e.target.value })} />
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-medium">Email *</label>
              <input type="email" className="form-control form-control-sm" required value={editForm.email} onChange={(e) => setEditForm({ ...editForm, email: e.target.value })} />
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-medium">Phone</label>
              <PhoneInput size="sm" value={editForm.phone} onChange={(v) => setEditForm({ ...editForm, phone: v })} />
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-medium">Role *</label>
              <select className="form-select form-select-sm" value={editForm.role_id} onChange={(e) => setEditForm({ ...editForm, role_id: e.target.value })}>
                {roles.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-medium">Status</label>
              <select
                className="form-select form-select-sm"
                value={editForm.status}
                onChange={(e) => setEditForm({ ...editForm, status: e.target.value })}
                disabled={currentUser?.id === editingUser.id}
              >
                <option value="Active">Active</option>
                <option value="Pending">Pending</option>
                <option value="Suspended">Suspended</option>
                <option value="Inactive">Inactive</option>
              </select>
            </div>
            <div className="col-md-6">
              <label className="form-label small fw-medium">Reset Password (optional)</label>
              <input
                type="password"
                autoComplete="new-password"
                minLength={8}
                className="form-control form-control-sm"
                placeholder="Leave blank to keep existing password"
                value={editForm.password}
                onChange={(e) => setEditForm({ ...editForm, password: e.target.value })}
              />
            </div>
          </div>
          <div className="d-flex gap-2 mt-3">
            <button type="submit" className="btn btn-sm btn-primary">Save Changes</button>
            <button type="button" className="btn btn-sm btn-outline-secondary" onClick={() => setEditingUser(null)}>Cancel</button>
          </div>
        </form>
      )}

      <div className="r2s-card overflow-hidden">
        <div className="table-responsive">
          <table className="table table-hover align-middle mb-0">
            <thead className="table-light">
              <tr>
                <th>Name</th>
                <th>Email</th>
                <th>Employee Directory Link</th>
                <th>Roles</th>
                <th>Account Access</th>
                <th className="text-end">Action</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => {
                const isSeparated =
                  u.employment_status && ["Terminated", "Inactive", "Notice Period"].includes(u.employment_status);
                const canDisable = u.status === "Active" || u.status === "Pending";
                const isSelf = currentUser?.id === u.id;
                return (
                  <tr key={u.id}>
                    <td className="small fw-medium">{u.full_name}</td>
                    <td className="small">{u.email}</td>
                    <td className="small">
                      {u.employee_code ? (
                        <span className="d-inline-flex align-items-center gap-1">
                          <span className="font-monospace">{u.employee_code}</span>
                          <StatusBadge status={u.employment_status} />
                        </span>
                      ) : (
                        <span className="text-muted">Admin / Unlinked</span>
                      )}
                    </td>
                    <td className="small">{(u.roles || []).map((r: any) => r.role__name).join(", ")}</td>
                    <td>
                      <StatusBadge status={u.status} />
                    </td>
                    <td className="text-end">
                      <div className="d-inline-flex gap-1">
                        <button
                          type="button"
                          onClick={() => startEditUser(u)}
                          className="btn btn-sm btn-outline-primary d-inline-flex align-items-center gap-1"
                        >
                          <Pencil size={13} /> Edit
                        </button>
                        {!isSelf && (
                          <>
                            <button
                              type="button"
                              onClick={() => toggleAccessStatus(u)}
                              className={`btn btn-sm ${
                                canDisable
                                  ? isSeparated
                                    ? "btn-danger"
                                    : "btn-outline-danger"
                                  : "btn-outline-success"
                              } d-inline-flex align-items-center gap-1`}
                            >
                              {canDisable ? (
                                <>
                                  <ShieldAlert size={13} /> Disable
                                </>
                              ) : (
                                <>
                                  <ShieldCheck size={13} /> Restore
                                </>
                              )}
                            </button>
                            <button
                              type="button"
                              onClick={() => handleRemoveUser(u)}
                              className="btn btn-sm btn-outline-danger d-inline-flex align-items-center gap-1"
                            >
                              <Trash2 size={13} /> Remove
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
              {users.length === 0 && (
                <tr>
                  <td colSpan={6} className="text-center text-muted py-4 small">
                    No users found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
