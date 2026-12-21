import React, { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Download, Plus, Search, Upload, UserCheck, UserPlus, Users, Clock } from "lucide-react";
import api from "../../services/api";
import { useAuth } from "../../contexts/AuthContext";
import { StatCard } from "../../components/StatCard";
import { StatusBadge } from "../../components/StatusBadge";
import { PhoneInput } from "../../components/PhoneInput";
import { UserAccessPanel } from "../../components/UserAccessPanel";

export const EmployeeDirectoryPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const { hasPermission } = useAuth();
  const canManageUsers = hasPermission("manage_users");
  const [activeTab, setActiveTab] = useState<"directory" | "access">("directory");
  const [employees, setEmployees] = useState<any[]>([]);
  const [summary, setSummary] = useState<any>(null);
  const [departments, setDepartments] = useState<any[]>([]);
  const [designations, setDesignations] = useState<any[]>([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [deptFilter, setDeptFilter] = useState(() => searchParams.get("department") || "");
  const [showAdd, setShowAdd] = useState(false);
  const CSV_TEMPLATE =
    "employee_code,first_name,last_name,email,phone,department_code,designation_code,employment_type,employment_status,date_of_joining\n" +
    "EMP-101,Aarav,Sharma,aarav@company.com,+91 9876543210,,,Full-Time,Onboarding,2026-12-20\n";

  const [showImport, setShowImport] = useState(false);
  const [csvText, setCsvText] = useState(CSV_TEMPLATE.trim());
  const [uploadedFileName, setUploadedFileName] = useState("");
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  const [form, setForm] = useState({
    employee_code: "",
    first_name: "",
    last_name: "",
    email: "",
    phone: "",
    department: "",
    designation: "",
    reporting_manager: "",
    employment_type: "Full-Time",
    employment_status: "Onboarding",
    date_of_joining: "",
  });

  const loadData = useCallback(async () => {
    const [empRes, sumRes, deptRes, desigRes] = await Promise.all([
      api.get("/company/hr/employees/", {
        params: {
          search: search || undefined,
          employment_status: statusFilter || undefined,
          department: deptFilter || undefined,
        },
      }),
      api.get("/company/hr/employees/summary/"),
      api.get("/company/hr/departments/"),
      api.get("/company/hr/designations/"),
    ]);
    setEmployees(empRes.data.results || []);
    setSummary(sumRes.data.data);
    setDepartments(deptRes.data.results || []);
    setDesignations(desigRes.data.results || []);
  }, [search, statusFilter, deptFilter]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await api.post("/company/hr/employees/", {
        ...form,
        department: form.department ? Number(form.department) : null,
        designation: form.designation ? Number(form.designation) : null,
        reporting_manager: form.reporting_manager ? Number(form.reporting_manager) : null,
        date_of_joining: form.date_of_joining || null,
      });
      setShowAdd(false);
      setForm({
        employee_code: "",
        first_name: "",
        last_name: "",
        email: "",
        phone: "",
        department: "",
        designation: "",
        reporting_manager: "",
        employment_type: "Full-Time",
        employment_status: "Onboarding",
        date_of_joining: "",
      });
      setMsg("Employee created successfully.");
      loadData();
    } catch (err: any) {
      setError(err.response?.data?.error?.message || "Failed to create employee.");
    }
  };

  const downloadCsvTemplate = () => {
    const blob = new Blob([CSV_TEMPLATE], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", "r2s_employee_import_template.csv");
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  const handleOpenBulkImport = () => {
    const next = !showImport;
    setShowImport(next);
    if (next) {
      downloadCsvTemplate();
    }
  };

  const handleCsvFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadedFileName(file.name);
    const text = await file.text();
    setCsvText(text.replace(/^\uFEFF/, ""));
  };

  const handleBulkImport = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setMsg("");
    try {
      const res = await api.post("/company/hr/employees/bulk-import/", { csv_content: csvText });
      const errList: string[] = res.data.errors || [];
      setMsg(`Imported ${res.data.created} employee(s) successfully.`);
      if (errList.length > 0) {
        setError(errList.join(" | "));
      } else {
        setShowImport(false);
      }
      loadData();
    } catch (err: any) {
      setError(err.response?.data?.error?.message || "Bulk import failed.");
    }
  };

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">Employee Directory</h4>
          <p className="text-muted small mb-0">Manage workforce profiles, onboarding, and lifecycle</p>
        </div>
        <div className="d-flex gap-2">
          {activeTab === "directory" && (
            <>
              <button onClick={handleOpenBulkImport} className="btn btn-outline-primary d-flex align-items-center gap-2">
                <Upload size={16} /> Bulk CSV Import
              </button>
              <button onClick={() => setShowAdd(!showAdd)} className="btn btn-primary d-flex align-items-center gap-2">
                <Plus size={16} /> Add Employee
              </button>
            </>
          )}
        </div>
      </div>

      {canManageUsers && (
        <ul className="nav nav-tabs mb-4">
          <li className="nav-item">
            <button
              className={`nav-link ${activeTab === "directory" ? "active fw-semibold" : ""}`}
              onClick={() => setActiveTab("directory")}
            >
              Employee Directory ({employees.length})
            </button>
          </li>
          <li className="nav-item">
            <button
              className={`nav-link ${activeTab === "access" ? "active fw-semibold" : ""}`}
              onClick={() => setActiveTab("access")}
            >
              User Access &amp; Accounts
            </button>
          </li>
        </ul>
      )}

      {activeTab === "access" && canManageUsers ? (
        <UserAccessPanel onAccessUpdated={loadData} />
      ) : (
        <>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {error && <div className="alert alert-danger py-2 small">{error}</div>}

      {summary && (
        <div className="row g-3 mb-4">
          <div className="col-sm-6 col-xl-3">
            <StatCard title="Total Employees" value={summary.total} subtitle={`Limit: ${summary.employee_limit}`} icon={<Users size={20} />} />
          </div>
          <div className="col-sm-6 col-xl-3">
            <StatCard title="Active" value={summary.active} icon={<UserCheck size={20} />} accentClass="bg-success-subtle text-success" />
          </div>
          <div className="col-sm-6 col-xl-3">
            <StatCard title="Onboarding" value={summary.onboarding} icon={<UserPlus size={20} />} accentClass="bg-info-subtle text-info-emphasis" />
          </div>
          <div className="col-sm-6 col-xl-3">
            <StatCard title="Notice Period" value={summary.notice_period} icon={<Clock size={20} />} accentClass="bg-warning-subtle text-warning-emphasis" />
          </div>
        </div>
      )}

      {showAdd && (
        <form onSubmit={handleCreate} className="r2s-card p-4 mb-4">
          <h6 className="fw-bold mb-3">Add New Employee</h6>
          <div className="row g-3">
            <div className="col-md-3">
              <label className="form-label small fw-medium">Employee Code *</label>
              <input className="form-control" required value={form.employee_code} onChange={(e) => setForm({ ...form, employee_code: e.target.value })} placeholder="EMP-001" />
            </div>
            <div className="col-md-3">
              <label className="form-label small fw-medium">First Name *</label>
              <input className="form-control" required value={form.first_name} onChange={(e) => setForm({ ...form, first_name: e.target.value })} />
            </div>
            <div className="col-md-3">
              <label className="form-label small fw-medium">Last Name *</label>
              <input className="form-control" required value={form.last_name} onChange={(e) => setForm({ ...form, last_name: e.target.value })} />
            </div>
            <div className="col-md-3">
              <label className="form-label small fw-medium">Work Email *</label>
              <input type="email" className="form-control" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            </div>
            <div className="col-md-3">
              <label className="form-label small fw-medium">Department</label>
              <select className="form-select" value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })}>
                <option value="">Select Department</option>
                {departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
              </select>
            </div>
            <div className="col-md-3">
              <label className="form-label small fw-medium">Designation</label>
              <select className="form-select" value={form.designation} onChange={(e) => setForm({ ...form, designation: e.target.value })}>
                <option value="">Select Designation</option>
                {designations.map((d) => <option key={d.id} value={d.id}>{d.title}</option>)}
              </select>
            </div>
            <div className="col-md-3">
              <label className="form-label small fw-medium">Reporting Manager</label>
              <select className="form-select" value={form.reporting_manager} onChange={(e) => setForm({ ...form, reporting_manager: e.target.value })}>
                <option value="">None (Top Level)</option>
                {employees.map((e) => <option key={e.id} value={e.id}>{e.full_name} ({e.employee_code})</option>)}
              </select>
            </div>
            <div className="col-md-3">
              <label className="form-label small fw-medium">Status</label>
              <select className="form-select" value={form.employment_status} onChange={(e) => setForm({ ...form, employment_status: e.target.value })}>
                <option value="Onboarding">Onboarding</option>
                <option value="Probation">Probation</option>
                <option value="Active">Active</option>
              </select>
            </div>
            <div className="col-md-3">
              <label className="form-label small fw-medium">Employment Type</label>
              <select className="form-select" value={form.employment_type} onChange={(e) => setForm({ ...form, employment_type: e.target.value })}>
                <option value="Full-Time">Full-Time</option>
                <option value="Part-Time">Part-Time</option>
                <option value="Contract">Contract</option>
                <option value="Intern">Intern</option>
              </select>
            </div>
            <div className="col-md-3">
              <label className="form-label small fw-medium">Date of Joining</label>
              <input type="date" className="form-control" value={form.date_of_joining} onChange={(e) => setForm({ ...form, date_of_joining: e.target.value })} />
            </div>
            <div className="col-md-3">
              <label className="form-label small fw-medium">Phone</label>
              <PhoneInput value={form.phone} onChange={(val) => setForm({ ...form, phone: val })} />
            </div>
          </div>
          <div className="mt-3 d-flex gap-2">
            <button type="submit" className="btn btn-primary">Save Employee</button>
            <button type="button" onClick={() => setShowAdd(false)} className="btn btn-outline-secondary">Cancel</button>
          </div>
        </form>
      )}

      {showImport && (
        <form onSubmit={handleBulkImport} className="r2s-card p-4 mb-4">
          <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
            <div>
              <h6 className="fw-bold mb-1">Bulk CSV Employee Import</h6>
              <p className="text-muted small mb-0">
                Template downloaded automatically (<code>r2s_employee_import_template.csv</code>). Upload your filled <code>.csv</code> file or edit rows below.
              </p>
            </div>
            <button type="button" onClick={downloadCsvTemplate} className="btn btn-sm btn-outline-secondary d-flex align-items-center gap-1">
              <Download size={14} /> Download CSV Template
            </button>
          </div>
          <div className="my-3">
            <label className="form-label small fw-medium mb-1">Upload Filled .csv File</label>
            <input
              type="file"
              accept=".csv,text/csv"
              className="form-control form-control-sm"
              onChange={handleCsvFileUpload}
            />
            {uploadedFileName && (
              <div className="text-success small mt-1">Loaded file: <strong>{uploadedFileName}</strong></div>
            )}
          </div>
          <textarea className="form-control font-monospace small mb-3" rows={5} value={csvText} onChange={(e) => setCsvText(e.target.value)} />
          <div className="d-flex gap-2">
            <button type="submit" className="btn btn-primary">Run Import</button>
            <button type="button" onClick={() => setShowImport(false)} className="btn btn-outline-secondary">Cancel</button>
          </div>
        </form>
      )}

      <div className="r2s-card p-3 mb-3">
        <div className="row g-2">
          <div className="col-md-5">
            <div className="input-group">
              <span className="input-group-text bg-white"><Search size={16} /></span>
              <input className="form-control" placeholder="Search by code, name, or email..." value={search} onChange={(e) => setSearch(e.target.value)} />
            </div>
          </div>
          <div className="col-md-3">
            <select className="form-select" value={deptFilter} onChange={(e) => setDeptFilter(e.target.value)}>
              <option value="">All Departments</option>
              {departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </select>
          </div>
          <div className="col-md-3">
            <select className="form-select" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
              <option value="">All Statuses</option>
              <option value="Onboarding">Onboarding</option>
              <option value="Probation">Probation</option>
              <option value="Active">Active</option>
              <option value="Notice Period">Notice Period</option>
              <option value="Terminated">Terminated</option>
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
                <th>Employee</th>
                <th>Department</th>
                <th>Designation</th>
                <th>Manager</th>
                <th>Status</th>
                <th className="text-end">Profile</th>
              </tr>
            </thead>
            <tbody>
              {employees.map((e) => (
                <tr key={e.id}>
                  <td className="small fw-semibold">{e.employee_code}</td>
                  <td>
                    <Link to={`/company/employees/${e.id}`} className="fw-semibold text-decoration-none">
                      {e.full_name}
                    </Link>
                    <div className="small text-muted">{e.email}</div>
                  </td>
                  <td className="small">{e.department_name || "—"}</td>
                  <td className="small">{e.designation_title || "—"}</td>
                  <td className="small">{e.manager_name || "—"}</td>
                  <td><StatusBadge status={e.employment_status} /></td>
                  <td className="text-end">
                    <Link to={`/company/employees/${e.id}`} className="btn btn-sm btn-outline-primary">View</Link>
                  </td>
                </tr>
              ))}
              {employees.length === 0 && (
                <tr><td colSpan={7} className="text-center text-muted py-4 small">No employees found.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
        </>
      )}
    </div>
  );
};
