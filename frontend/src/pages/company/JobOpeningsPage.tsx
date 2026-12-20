import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Eye, Pencil, PlusCircle, Trash2 } from "lucide-react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";

const EMPTY_JOB_FORM = {
  title: "",
  department: "",
  designation: "",
  employment_type: "Full-Time",
  location: "Chennai",
  openings_count: 1,
  status: "Open",
  description: "",
};

export const JobOpeningsPage: React.FC = () => {
  const [jobs, setJobs] = useState<any[]>([]);
  const [departments, setDepartments] = useState<any[]>([]);
  const [designations, setDesignations] = useState<any[]>([]);
  const [form, setForm] = useState({ ...EMPTY_JOB_FORM });
  const [editingJob, setEditingJob] = useState<any | null>(null);
  const [viewingJob, setViewingJob] = useState<any | null>(null);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = () => {
    api.get("/company/ops/jobs/").then((res) => setJobs(res.data.results || []));
    api.get("/company/hr/departments/").then((res) => setDepartments(res.data.results || []));
    api.get("/company/hr/designations/").then((res) => setDesignations(res.data.results || []));
  };

  useEffect(() => {
    load();
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      const payload: any = {
        title: form.title.trim(),
        department: form.department ? Number(form.department) : null,
        designation: form.designation ? Number(form.designation) : null,
        employment_type: form.employment_type,
        location: form.location.trim(),
        openings_count: Number(form.openings_count) || 1,
        status: form.status,
        description: form.description,
      };
      if (editingJob) {
        await api.patch(`/company/ops/jobs/${editingJob.id}/`, payload);
        setMsg(`Updated job opening ${editingJob.code}.`);
        setEditingJob(null);
      } else {
        const res = await api.post("/company/ops/jobs/", payload);
        setMsg(`Posted job opening ${res.data.title} (${res.data.code}).`);
      }
      setForm({ ...EMPTY_JOB_FORM });
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to save job opening.");
    }
  };

  const startEdit = (j: any) => {
    setMsg("");
    setErr("");
    setEditingJob(j);
    setForm({
      title: j.title || "",
      department: j.department ? String(j.department) : "",
      designation: j.designation ? String(j.designation) : "",
      employment_type: j.employment_type || "Full-Time",
      location: j.location || "",
      openings_count: j.openings_count || 1,
      status: j.status || "Open",
      description: j.description || "",
    });
  };

  const deleteJob = async (j: any) => {
    if (!window.confirm(`Delete job opening ${j.code} (${j.title})?`)) return;
    setMsg("");
    setErr("");
    try {
      await api.delete(`/company/ops/jobs/${j.id}/`);
      setMsg(`Deleted job opening ${j.code}.`);
      if (editingJob?.id === j.id) {
        setEditingJob(null);
        setForm({ ...EMPTY_JOB_FORM });
      }
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Cannot delete job opening with linked candidates.");
    }
  };

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">Job Openings &amp; Requisitions</h4>
          <p className="text-muted small mb-0">
            Create job openings with detailed job descriptions (codes auto-generate as JO_10000+ID)
          </p>
        </div>
        <Link to="/company/recruitment/tracking" className="btn btn-sm btn-outline-primary d-inline-flex align-items-center gap-1">
          Go to Applicant Tracking <ArrowRight size={14} />
        </Link>
      </div>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      <div className="r2s-card p-4 mb-4">
        <div className="d-flex justify-content-between align-items-center mb-3">
          <h6 className="fw-bold mb-0 d-flex align-items-center gap-2">
            <PlusCircle size={16} className="text-primary" />
            {editingJob ? `Edit Job Opening (${editingJob.code})` : "Create New Job Opening"}
          </h6>
          <span className="text-muted small">
            {editingJob ? `Code: ${editingJob.code}` : "Auto Code: JO_10000+ID"}
          </span>
        </div>

        <form onSubmit={handleSubmit} className="row g-3">
          <div className="col-md-4">
            <label className="form-label small fw-medium mb-1">Job Title *</label>
            <input
              className="form-control form-control-sm"
              required
              placeholder="e.g., Senior Design Engineer"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
            />
          </div>
          <div className="col-md-3">
            <label className="form-label small fw-medium mb-1">Department</label>
            <select
              className="form-select form-select-sm"
              value={form.department}
              onChange={(e) => setForm({ ...form, department: e.target.value })}
            >
              <option value="">-- Select Department --</option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name} ({d.code})
                </option>
              ))}
            </select>
          </div>
          <div className="col-md-3">
            <label className="form-label small fw-medium mb-1">Designation</label>
            <select
              className="form-select form-select-sm"
              value={form.designation}
              onChange={(e) => setForm({ ...form, designation: e.target.value })}
            >
              <option value="">-- Select Designation --</option>
              {designations.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.title} ({d.code})
                </option>
              ))}
            </select>
          </div>
          <div className="col-md-2">
            <label className="form-label small fw-medium mb-1">Employment Type</label>
            <select
              className="form-select form-select-sm"
              value={form.employment_type}
              onChange={(e) => setForm({ ...form, employment_type: e.target.value })}
            >
              <option value="Full-Time">Full-Time</option>
              <option value="Part-Time">Part-Time</option>
              <option value="Contract">Contract</option>
              <option value="Intern">Intern</option>
              <option value="Consultant">Consultant</option>
            </select>
          </div>

          <div className="col-md-4">
            <label className="form-label small fw-medium mb-1">Work Location</label>
            <input
              className="form-control form-control-sm"
              placeholder="e.g., Chennai / Hybrid"
              value={form.location}
              onChange={(e) => setForm({ ...form, location: e.target.value })}
            />
          </div>
          <div className="col-md-2">
            <label className="form-label small fw-medium mb-1">No. of Openings *</label>
            <input
              type="number"
              min={1}
              required
              className="form-control form-control-sm"
              value={form.openings_count}
              onChange={(e) => setForm({ ...form, openings_count: Number(e.target.value) || 1 })}
            />
          </div>
          <div className="col-md-2">
            <label className="form-label small fw-medium mb-1">Status</label>
            <select
              className="form-select form-select-sm"
              value={form.status}
              onChange={(e) => setForm({ ...form, status: e.target.value })}
            >
              <option value="Open">Open</option>
              <option value="Draft">Draft</option>
              <option value="On Hold">On Hold</option>
              <option value="Closed">Closed</option>
            </select>
          </div>

          <div className="col-12">
            <label className="form-label small fw-medium mb-1">Detailed Job Description</label>
            <textarea
              rows={4}
              className="form-control form-control-sm"
              placeholder="Outline key responsibilities, required technical skills, qualifications, certifications, and reporting structure..."
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
          </div>

          <div className="col-12 d-flex gap-2">
            <button type="submit" className="btn btn-sm btn-primary px-4">
              {editingJob ? "Update Job Opening" : "Post Job Opening"}
            </button>
            {editingJob && (
              <button
                type="button"
                className="btn btn-sm btn-outline-secondary"
                onClick={() => {
                  setEditingJob(null);
                  setForm({ ...EMPTY_JOB_FORM });
                }}
              >
                Cancel Edit
              </button>
            )}
          </div>
        </form>
      </div>

      {viewingJob && (
        <div className="r2s-card p-4 mb-4 border-primary">
          <div className="d-flex justify-content-between align-items-start mb-2">
            <div>
              <h6 className="fw-bold mb-0">
                {viewingJob.code} · {viewingJob.title}
              </h6>
              <small className="text-muted">
                {[viewingJob.department_name, viewingJob.designation_title, viewingJob.location, viewingJob.employment_type]
                  .filter(Boolean)
                  .join(" · ")}
              </small>
            </div>
            <button type="button" className="btn btn-sm btn-outline-secondary" onClick={() => setViewingJob(null)}>
              Close
            </button>
          </div>
          <div className="p-3 bg-light rounded small" style={{ whiteSpace: "pre-wrap" }}>
            {viewingJob.description || "No detailed job description added yet."}
          </div>
        </div>
      )}

      <div className="r2s-card overflow-hidden">
        <div className="table-responsive">
          <table className="table table-hover align-middle mb-0">
            <thead className="table-light">
              <tr>
                <th>Job Code</th>
                <th>Role &amp; Department</th>
                <th>Location</th>
                <th>Openings</th>
                <th>Candidates</th>
                <th>Status</th>
                <th className="text-end">Actions</th>
              </tr>
            </thead>
            <tbody>
              {jobs.map((j) => (
                <tr key={j.id}>
                  <td className="small fw-semibold font-monospace">{j.code}</td>
                  <td>
                    <div className="small fw-semibold">{j.title}</div>
                    <div className="text-muted" style={{ fontSize: "0.73rem" }}>
                      {[j.department_name, j.employment_type].filter(Boolean).join(" · ")}
                    </div>
                  </td>
                  <td className="small">{j.location || "—"}</td>
                  <td className="small">{j.openings_count}</td>
                  <td className="small">
                    <Link to={`/company/recruitment/tracking?job=${j.id}`} className="text-decoration-none fw-medium">
                      {j.candidate_count} Applicant(s)
                    </Link>
                  </td>
                  <td>
                    <StatusBadge status={j.status === "Open" ? "Active" : j.status} />
                  </td>
                  <td className="text-end">
                    <div className="btn-group btn-group-sm">
                      <button
                        type="button"
                        className="btn btn-outline-secondary"
                        title="View Job Description"
                        onClick={() => setViewingJob(j)}
                      >
                        <Eye size={13} />
                      </button>
                      <button
                        type="button"
                        className="btn btn-outline-primary"
                        title="Edit Job Opening"
                        onClick={() => startEdit(j)}
                      >
                        <Pencil size={13} />
                      </button>
                      <button
                        type="button"
                        className="btn btn-outline-danger"
                        title="Delete Job Opening"
                        onClick={() => deleteJob(j)}
                      >
                        <Trash2 size={13} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {jobs.length === 0 && (
                <tr>
                  <td colSpan={7} className="text-center text-muted py-4 small">
                    No job openings created yet.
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
