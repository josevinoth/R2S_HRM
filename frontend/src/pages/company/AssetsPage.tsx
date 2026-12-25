import React, { useCallback, useEffect, useState } from "react";
import api from "../../services/api";
import { useAuth } from "../../contexts/AuthContext";
import { StatusBadge } from "../../components/StatusBadge";

export const AssetsPage: React.FC<{ mode?: "admin" | "ess" }> = ({ mode = "admin" }) => {
  const { hasPermission } = useAuth();
  const isEssMode = mode === "ess";
  const canManageAssets = !isEssMode && (hasPermission("edit_employee") || hasPermission("delete_employee"));

  const [assets, setAssets] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [assignMap, setAssignMap] = useState<Record<number, string>>({});
  const [err, setErr] = useState("");
  const [form, setForm] = useState({
    asset_tag: "",
    name: "",
    category: "Laptop",
    make: "",
    model_name: "",
    serial_number: "",
    purchase_cost: "0.00",
  });

  const load = useCallback(() => {
    api.get("/company/enterprise/assets/").then((res) => setAssets(res.data.results || []));
    if (canManageAssets) {
      api.get("/company/hr/employees/").then((res) => setEmployees(res.data.results || []));
    }
  }, [canManageAssets]);

  useEffect(() => {
    load();
  }, [load]);

  const createAsset = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    try {
      await api.post("/company/enterprise/assets/", form);
      setForm({
        asset_tag: "",
        name: "",
        category: "Laptop",
        make: "",
        model_name: "",
        serial_number: "",
        purchase_cost: "0.00",
      });
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to add asset.");
    }
  };

  const assignAsset = async (assetId: number) => {
    const empId = assignMap[assetId] || employees[0]?.id;
    if (!empId) return;
    await api.post(`/company/enterprise/assets/${assetId}/assign/`, { employee_id: Number(empId) });
    load();
  };

  const returnAsset = async (assetId: number) => {
    await api.post(`/company/enterprise/assets/${assetId}/return-asset/`);
    load();
  };

  const deleteAsset = async (assetId: number) => {
    setErr("");
    try {
      await api.delete(`/company/enterprise/assets/${assetId}/`);
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Cannot delete asset.");
    }
  };

  return (
    <div>
      <h4 className="fw-bold mb-1">{isEssMode ? "My Assigned IT Assets" : "IT & Asset Management (HR / IT Admin)"}</h4>
      <p className="text-muted small mb-4">
        {isEssMode
          ? "Company laptops, ID cards, and equipment assigned to your profile"
          : "Track company laptops, ID cards, licenses, and employee asset allocations"}
      </p>

      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      {canManageAssets && (
        <form onSubmit={createAsset} className="r2s-card p-4 mb-4">
        <div className="row g-2 align-items-end">
          <div className="col-md-2">
            <label className="form-label small mb-1">Asset Tag *</label>
            <input className="form-control form-control-sm" placeholder="AST-01" required value={form.asset_tag} onChange={(e) => setForm({ ...form, asset_tag: e.target.value.toUpperCase() })} />
          </div>
          <div className="col-md-2">
            <label className="form-label small mb-1">Asset Name *</label>
            <input className="form-control form-control-sm" placeholder="MacBook Pro" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          </div>
          <div className="col-md-2">
            <label className="form-label small mb-1">Category</label>
            <select className="form-select form-select-sm" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
              <option value="Laptop">Laptop</option>
              <option value="Monitor">Monitor</option>
              <option value="Mobile">Mobile</option>
              <option value="ID Card">ID Card</option>
              <option value="Software License">Software License</option>
              <option value="Other">Other</option>
            </select>
          </div>
          <div className="col-md-2">
            <label className="form-label small mb-1">Make</label>
            <input className="form-control form-control-sm" placeholder="e.g., Apple, Dell" value={form.make} onChange={(e) => setForm({ ...form, make: e.target.value })} />
          </div>
          <div className="col-md-2">
            <label className="form-label small mb-1">Model</label>
            <input className="form-control form-control-sm" placeholder="e.g., Latitude 5440" value={form.model_name} onChange={(e) => setForm({ ...form, model_name: e.target.value })} />
          </div>
          <div className="col-md-2">
            <label className="form-label small mb-1">Serial #</label>
            <input className="form-control form-control-sm" placeholder="Serial Number" value={form.serial_number} onChange={(e) => setForm({ ...form, serial_number: e.target.value })} />
          </div>
          <div className="col-md-2">
            <label className="form-label small mb-1">Purchase Cost (₹)</label>
            <input type="number" step="0.01" className="form-control form-control-sm" placeholder="0.00" value={form.purchase_cost} onChange={(e) => setForm({ ...form, purchase_cost: e.target.value })} />
          </div>
          <div className="col-md-2">
            <button type="submit" className="btn btn-sm btn-primary w-100">Add Asset</button>
          </div>
        </div>
      </form>
      )}

      <div className="r2s-card overflow-hidden">
        <table className="table table-sm table-hover align-middle mb-0">
          <thead className="table-light">
            <tr><th>Tag</th><th>Asset</th><th>Category</th><th>Make &amp; Model</th><th>Assigned To</th><th>Status</th>{canManageAssets && <th className="text-end">Actions</th>}</tr>
          </thead>
          <tbody>
            {assets.map((a) => (
              <tr key={a.id}>
                <td className="small fw-semibold">{a.asset_tag}</td>
                <td className="small">
                  <div>{a.name}</div>
                  {a.serial_number && <div className="text-muted" style={{ fontSize: "0.72rem" }}>S/N: {a.serial_number}</div>}
                </td>
                <td className="small">{a.category}</td>
                <td className="small">{[a.make, a.model_name].filter(Boolean).join(" · ") || "—"}</td>
                <td className="small">{a.assigned_to_name || "—"}</td>
                <td><StatusBadge status={a.status === "Available" ? "Active" : a.status === "Assigned" ? "Trial" : "Pending"} /></td>
                {canManageAssets && (
                  <td className="text-end">
                    <div className="d-inline-flex gap-2 align-items-center">
                      {a.status === "Available" && employees.length > 0 && (
                        <>
                          <select className="form-select form-select-sm" style={{ width: 150 }} value={assignMap[a.id] || String(employees[0].id)} onChange={(e) => setAssignMap({ ...assignMap, [a.id]: e.target.value })}>
                            {employees.map((e) => <option key={e.id} value={e.id}>{e.full_name}</option>)}
                          </select>
                          <button onClick={() => assignAsset(a.id)} className="btn btn-sm btn-outline-primary">Assign</button>
                        </>
                      )}
                      {a.status === "Assigned" && (
                        <button onClick={() => returnAsset(a.id)} className="btn btn-sm btn-outline-success">Mark Returned</button>
                      )}
                      <button onClick={() => deleteAsset(a.id)} className="btn btn-sm btn-outline-danger">Delete</button>
                    </div>
                  </td>
                )}
              </tr>
            ))}
            {assets.length === 0 && (
              <tr><td colSpan={canManageAssets ? 7 : 6} className="text-center text-muted small py-4">No assigned assets found.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
