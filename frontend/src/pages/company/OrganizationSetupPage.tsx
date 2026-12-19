import React, { useEffect, useState } from "react";
import api from "../../services/api";

export const OrganizationSetupPage: React.FC = () => {
  const [departments, setDepartments] = useState<any[]>([]);
  const [designations, setDesignations] = useState<any[]>([]);
  const [deptName, setDeptName] = useState("");
  const [deptCode, setDeptCode] = useState("");
  const [desigTitle, setDesigTitle] = useState("");
  const [desigCode, setDesigCode] = useState("");
  const [desigLevel, setDesigLevel] = useState("");

  const load = () => {
    api.get("/company/hr/departments/").then((res) => setDepartments(res.data.results || []));
    api.get("/company/hr/designations/").then((res) => setDesignations(res.data.results || []));
  };

  useEffect(() => {
    load();
  }, []);

  const addDept = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/company/hr/departments/", { name: deptName, code: deptCode });
    setDeptName("");
    setDeptCode("");
    load();
  };

  const addDesig = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/company/hr/designations/", { title: desigTitle, code: desigCode, level: desigLevel });
    setDesigTitle("");
    setDesigCode("");
    setDesigLevel("");
    load();
  };

  return (
    <div>
      <h4 className="fw-bold mb-1">Departments &amp; Designations</h4>
      <p className="text-muted small mb-4">Configure your organization structure</p>

      <div className="row g-4">
        <div className="col-lg-6">
          <div className="r2s-card p-4 h-100">
            <h6 className="fw-bold mb-3">Departments</h6>
            <form onSubmit={addDept} className="row g-2 mb-3">
              <div className="col-5"><input className="form-control form-control-sm" placeholder="Name (e.g. Engineering)" required value={deptName} onChange={(e) => setDeptName(e.target.value)} /></div>
              <div className="col-4"><input className="form-control form-control-sm" placeholder="Code (ENG)" required value={deptCode} onChange={(e) => setDeptCode(e.target.value.toUpperCase())} /></div>
              <div className="col-3"><button type="submit" className="btn btn-sm btn-primary w-100">Add</button></div>
            </form>
            <table className="table table-sm mb-0">
              <thead className="table-light"><tr><th>Code</th><th>Department</th><th>Employees</th></tr></thead>
              <tbody>
                {departments.map((d) => (
                  <tr key={d.id}><td className="small fw-semibold">{d.code}</td><td className="small">{d.name}</td><td className="small">{d.employee_count}</td></tr>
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
            <table className="table table-sm mb-0">
              <thead className="table-light"><tr><th>Code</th><th>Title</th><th>Level</th></tr></thead>
              <tbody>
                {designations.map((d) => (
                  <tr key={d.id}><td className="small fw-semibold">{d.code}</td><td className="small">{d.title}</td><td className="small">{d.level || "—"}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};
