import React, { useEffect, useState } from "react";
import { Pencil, Trash2, Check, X } from "lucide-react";
import api from "../../services/api";

export const OrganizationSetupPage: React.FC = () => {
  const [departments, setDepartments] = useState<any[]>([]);
  const [designations, setDesignations] = useState<any[]>([]);
  const [deptName, setDeptName] = useState("");
  const [deptCode, setDeptCode] = useState("");
  const [desigTitle, setDesigTitle] = useState("");
  const [desigCode, setDesigCode] = useState("");
  const [desigLevel, setDesigLevel] = useState("");

  const [editDeptId, setEditDeptId] = useState<number | null>(null);
  const [editDeptForm, setEditDeptForm] = useState({ name: "", code: "" });

  const [editDesigId, setEditDesigId] = useState<number | null>(null);
  const [editDesigForm, setEditDesigForm] = useState({ title: "", code: "", level: "" });

  const [err, setErr] = useState("");

  const load = () => {
    api.get("/company/hr/departments/").then((res) => setDepartments(res.data.results || []));
    api.get("/company/hr/designations/").then((res) => setDesignations(res.data.results || []));
  };

  useEffect(() => {
    load();
  }, []);

  const addDept = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    try {
      await api.post("/company/hr/departments/", { name: deptName, code: deptCode });
      setDeptName("");
      setDeptCode("");
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to add department.");
    }
  };

  const saveDeptEdit = async (id: number) => {
    setErr("");
    try {
      await api.patch(`/company/hr/departments/${id}/`, editDeptForm);
      setEditDeptId(null);
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to update department.");
    }
  };

  const deleteDept = async (id: number) => {
    setErr("");
    try {
      await api.delete(`/company/hr/departments/${id}/`);
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Cannot delete department.");
    }
  };

  const addDesig = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    try {
      await api.post("/company/hr/designations/", { title: desigTitle, code: desigCode, level: desigLevel });
      setDesigTitle("");
      setDesigCode("");
      setDesigLevel("");
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to add designation.");
    }
  };

  const saveDesigEdit = async (id: number) => {
    setErr("");
    try {
      await api.patch(`/company/hr/designations/${id}/`, editDesigForm);
      setEditDesigId(null);
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to update designation.");
    }
  };

  const deleteDesig = async (id: number) => {
    setErr("");
    try {
      await api.delete(`/company/hr/designations/${id}/`);
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Cannot delete designation.");
    }
  };

  return (
    <div>
      <h4 className="fw-bold mb-1">Departments &amp; Designations</h4>
      <p className="text-muted small mb-4">Configure, edit, and manage your organization structure</p>

      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      <div className="row g-4">
        <div className="col-lg-6">
          <div className="r2s-card p-4 h-100">
            <h6 className="fw-bold mb-3">Departments</h6>
            <form onSubmit={addDept} className="row g-2 mb-3">
              <div className="col-5"><input className="form-control form-control-sm" placeholder="Name (e.g. Engineering)" required value={deptName} onChange={(e) => setDeptName(e.target.value)} /></div>
              <div className="col-4"><input className="form-control form-control-sm" placeholder="Code (ENG)" required value={deptCode} onChange={(e) => setDeptCode(e.target.value.toUpperCase())} /></div>
              <div className="col-3"><button type="submit" className="btn btn-sm btn-primary w-100">Add</button></div>
            </form>
            <table className="table table-sm align-middle mb-0">
              <thead className="table-light"><tr><th>Code</th><th>Department</th><th>Employees</th><th className="text-end">Actions</th></tr></thead>
              <tbody>
                {departments.map((d) => (
                  <tr key={d.id}>
                    {editDeptId === d.id ? (
                      <>
                        <td><input className="form-control form-control-sm" value={editDeptForm.code} onChange={(e) => setEditDeptForm({ ...editDeptForm, code: e.target.value.toUpperCase() })} /></td>
                        <td><input className="form-control form-control-sm" value={editDeptForm.name} onChange={(e) => setEditDeptForm({ ...editDeptForm, name: e.target.value })} /></td>
                        <td className="small">{d.employee_count}</td>
                        <td className="text-end">
                          <div className="btn-group btn-group-sm">
                            <button onClick={() => saveDeptEdit(d.id)} className="btn btn-success" title="Save"><Check size={14} /></button>
                            <button onClick={() => setEditDeptId(null)} className="btn btn-outline-secondary" title="Cancel"><X size={14} /></button>
                          </div>
                        </td>
                      </>
                    ) : (
                      <>
                        <td className="small fw-semibold">{d.code}</td>
                        <td className="small">{d.name}</td>
                        <td className="small">{d.employee_count}</td>
                        <td className="text-end">
                          <div className="btn-group btn-group-sm">
                            <button
                              onClick={() => { setEditDeptId(d.id); setEditDeptForm({ name: d.name, code: d.code }); }}
                              className="btn btn-outline-primary"
                              title="Edit"
                            >
                              <Pencil size={14} />
                            </button>
                            <button onClick={() => deleteDept(d.id)} className="btn btn-outline-danger" title="Delete">
                              <Trash2 size={14} />
                            </button>
                          </div>
                        </td>
                      </>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="col-lg-6">
          <div className="r2s-card p-4 h-100">
            <h6 className="fw-bold mb-3">Designations</h6>
            <form onSubmit={addDesig} className="row g-2 mb-3">
              <div className="col-4"><input className="form-control form-control-sm" placeholder="Title" required value={desigTitle} onChange={(e) => setDesigTitle(e.target.value)} /></div>
              <div className="col-3"><input className="form-control form-control-sm" placeholder="Code" required value={desigCode} onChange={(e) => setDesigCode(e.target.value.toUpperCase())} /></div>
              <div className="col-2"><input className="form-control form-control-sm" placeholder="Level" value={desigLevel} onChange={(e) => setDesigLevel(e.target.value)} /></div>
              <div className="col-3"><button type="submit" className="btn btn-sm btn-primary w-100">Add</button></div>
            </form>
            <table className="table table-sm align-middle mb-0">
              <thead className="table-light"><tr><th>Code</th><th>Title</th><th>Level</th><th className="text-end">Actions</th></tr></thead>
              <tbody>
                {designations.map((d) => (
                  <tr key={d.id}>
                    {editDesigId === d.id ? (
                      <>
                        <td><input className="form-control form-control-sm" value={editDesigForm.code} onChange={(e) => setEditDesigForm({ ...editDesigForm, code: e.target.value.toUpperCase() })} /></td>
                        <td><input className="form-control form-control-sm" value={editDesigForm.title} onChange={(e) => setEditDesigForm({ ...editDesigForm, title: e.target.value })} /></td>
                        <td><input className="form-control form-control-sm" value={editDesigForm.level} onChange={(e) => setEditDesigForm({ ...editDesigForm, level: e.target.value })} /></td>
                        <td className="text-end">
                          <div className="btn-group btn-group-sm">
                            <button onClick={() => saveDesigEdit(d.id)} className="btn btn-success" title="Save"><Check size={14} /></button>
                            <button onClick={() => setEditDesigId(null)} className="btn btn-outline-secondary" title="Cancel"><X size={14} /></button>
                          </div>
                        </td>
                      </>
                    ) : (
                      <>
                        <td className="small fw-semibold">{d.code}</td>
                        <td className="small">{d.title}</td>
                        <td className="small">{d.level || "—"}</td>
                        <td className="text-end">
                          <div className="btn-group btn-group-sm">
                            <button
                              onClick={() => { setEditDesigId(d.id); setEditDesigForm({ title: d.title, code: d.code, level: d.level || "" }); }}
                              className="btn btn-outline-primary"
                              title="Edit"
                            >
                              <Pencil size={14} />
                            </button>
                            <button onClick={() => deleteDesig(d.id)} className="btn btn-outline-danger" title="Delete">
                              <Trash2 size={14} />
                            </button>
                          </div>
                        </td>
                      </>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};
