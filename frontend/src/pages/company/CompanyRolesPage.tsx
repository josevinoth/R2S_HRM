import React, { useEffect, useState } from "react";
import api from "../../services/api";

export const CompanyRolesPage: React.FC = () => {
  const [roles, setRoles] = useState<any[]>([]);
  const [permissions, setPermissions] = useState<any[]>([]);
  const [showNew, setShowNew] = useState(false);
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [selectedPerms, setSelectedPerms] = useState<string[]>([]);

  const load = () => {
    api.get("/company/roles/").then((res) => setRoles(res.data.results || []));
    api.get("/company/permissions/").then((res) => setPermissions(res.data.results || []));
  };

  useEffect(() => {
    load();
  }, []);

  const togglePerm = (pcode: string) => {
    setSelectedPerms((prev) => (prev.includes(pcode) ? prev.filter((p) => p !== pcode) : [...prev, pcode]));
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/company/roles/", { name, code, permission_codes: selectedPerms });
    setShowNew(false);
    setName("");
    setCode("");
    setSelectedPerms([]);
    load();
  };

  return (
    <div>
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h4 className="fw-bold mb-1">Role &amp; Permission Management</h4>
          <p className="text-muted small mb-0">System roles and custom company RBAC roles</p>
        </div>
        <button onClick={() => setShowNew(!showNew)} className="btn btn-primary">
          {showNew ? "Close" : "+ Custom Role"}
        </button>
      </div>

      {showNew && (
        <form onSubmit={handleCreate} className="r2s-card p-4 mb-4">
          <div className="row g-3 mb-3">
            <div className="col-md-6">
              <label className="form-label small fw-medium">Role Name</label>
              <input className="form-control" required value={name} onChange={(e) => setName(e.target.value)} />
            </div>
            <div className="col-md-6">
              <label className="form-label small fw-medium">Role Code</label>
              <input className="form-control" required value={code} onChange={(e) => setCode(e.target.value.toUpperCase())} />
            </div>
          </div>
          <label className="form-label small fw-medium">Granular Permissions</label>
          <div className="row g-2 mb-3">
            {permissions.map((p) => (
              <div className="col-md-4" key={p.code}>
                <div className="form-check">
                  <input
                    type="checkbox"
                    className="form-check-input"
                    id={`perm-${p.code}`}
                    checked={selectedPerms.includes(p.code)}
                    onChange={() => togglePerm(p.code)}
                  />
                  <label className="form-check-label small" htmlFor={`perm-${p.code}`}>
                    {p.name}
                  </label>
                </div>
              </div>
            ))}
          </div>
          <button type="submit" className="btn btn-primary">Create Custom Role</button>
        </form>
      )}

      <div className="row g-3">
        {roles.map((r) => (
          <div className="col-md-6" key={r.id}>
            <div className="r2s-card p-3 h-100">
              <div className="d-flex justify-content-between align-items-center mb-2">
                <h6 className="fw-bold mb-0">{r.name}</h6>
                <span className="badge bg-light text-dark border">{r.is_system_role ? "System" : "Custom"}</span>
              </div>
              <p className="text-muted small mb-2">{r.description}</p>
              <div className="d-flex flex-wrap gap-1">
                {(r.permissions || []).map((p: string) => (
                  <span key={p} className="badge bg-primary-subtle text-primary" style={{ fontSize: "0.7rem" }}>
                    {p}
                  </span>
                ))}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
