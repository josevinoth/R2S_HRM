import React, { useCallback, useEffect, useState } from "react";
import { Briefcase, ExternalLink, FileText, Upload } from "lucide-react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";
import { PhoneInput } from "../../components/PhoneInput";

export const EssPortalPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [phone, setPhone] = useState("");
  const [personalEmail, setPersonalEmail] = useState("");
  const [address, setAddress] = useState("");
  const [emergName, setEmergName] = useState("");
  const [emergPhone, setEmergPhone] = useState("");
  const [emergRel, setEmergRel] = useState("");
  const [saved, setSaved] = useState(false);

  const [docTitle, setDocTitle] = useState("");
  const [docCategory, setDocCategory] = useState("Identity");
  const [docFile, setDocFile] = useState<File | null>(null);
  const [docMsg, setDocMsg] = useState("");
  const [docErr, setDocErr] = useState("");

  const load = useCallback(() => {
    api.get("/company/hr/ess/me/").then((res) => {
      setData(res.data);
      if (res.data.employee) {
        const e = res.data.employee;
        setPhone(e.phone || "");
        setPersonalEmail(e.personal_email || "");
        setAddress(e.current_address || "");
        setEmergName(e.emergency_contact_name || "");
        setEmergPhone(e.emergency_contact_phone || "");
        setEmergRel(e.emergency_contact_relation || "");
      }
    });
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaved(false);
    await api.patch("/company/hr/ess/me/", {
      phone,
      personal_email: personalEmail,
      current_address: address,
      emergency_contact_name: emergName,
      emergency_contact_phone: emergPhone,
      emergency_contact_relation: emergRel,
    });
    setSaved(true);
    load();
  };

  const handleUploadDoc = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!docFile) return;
    setDocMsg("");
    setDocErr("");
    try {
      const fd = new FormData();
      fd.append("title", docTitle || docFile.name);
      fd.append("category", docCategory);
      fd.append("file", docFile);
      await api.post("/company/hr/ess/documents/", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setDocMsg("Document uploaded to your employee file.");
      setDocTitle("");
      setDocFile(null);
      load();
    } catch (err: any) {
      setDocErr(err.response?.data?.error?.message || "Failed to upload document.");
    }
  };

  if (!data) return <div className="text-center py-5"><div className="spinner-border text-primary" /></div>;
  if (!data.employee) {
    return (
      <div className="r2s-card p-4">
        <h5 className="fw-bold mb-1">My Profile &amp; Documents (ESS)</h5>
        <p className="text-muted small mb-0">No employee profile is linked to your user account yet.</p>
      </div>
    );
  }

  const emp = data.employee;
  const docs = data.documents || [];

  return (
    <div>
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h4 className="fw-bold mb-1">My Profile &amp; Documents</h4>
          <p className="text-muted small mb-0">
            {emp.employee_code} · {emp.full_name} · {emp.designation_title || "Employee"}
          </p>
        </div>
        <StatusBadge status={emp.employment_status} />
      </div>

      {saved && <div className="alert alert-success py-2 small">Personal and contact details updated.</div>}

      <div className="row g-4 mb-4">
        {/* Employment & Personal Info (Read-Only) */}
        <div className="col-lg-6">
          <div className="r2s-card p-4 h-100">
            <h6 className="fw-bold mb-3 d-flex align-items-center gap-2">
              <Briefcase size={16} className="text-primary" /> Employment &amp; Personal Information
            </h6>
            <div className="row g-2 small">
              <div className="col-6">
                <div className="text-muted">Employee Code</div>
                <div className="fw-semibold">{emp.employee_code}</div>
              </div>
              <div className="col-6">
                <div className="text-muted">Work Email</div>
                <div className="fw-semibold text-truncate">{emp.email}</div>
              </div>
              <div className="col-6">
                <div className="text-muted">Department</div>
                <div className="fw-semibold">{emp.department_name || "—"}</div>
              </div>
              <div className="col-6">
                <div className="text-muted">Designation</div>
                <div className="fw-semibold">{emp.designation_title || "—"}</div>
              </div>
              <div className="col-6">
                <div className="text-muted">Branch / Location</div>
                <div className="fw-semibold">{emp.branch_name || emp.work_location || "—"}</div>
              </div>
              <div className="col-6">
                <div className="text-muted">Reporting Manager</div>
                <div className="fw-semibold">{emp.manager_name || "—"}</div>
              </div>
              <div className="col-6">
                <div className="text-muted">Employment Type</div>
                <div className="fw-semibold">{emp.employment_type || "—"}</div>
              </div>
              <div className="col-6">
                <div className="text-muted">Date of Joining</div>
                <div className="fw-semibold">{emp.date_of_joining || "—"}</div>
              </div>
              <div className="col-6">
                <div className="text-muted">Gender / DOB</div>
                <div className="fw-semibold">
                  {[emp.gender, emp.date_of_birth].filter(Boolean).join(" · ") || "—"}
                </div>
              </div>
              <div className="col-6">
                <div className="text-muted">PAN / Bank (Masked)</div>
                <div className="fw-semibold">{[emp.masked_pan, emp.masked_bank_account].filter(Boolean).join(" · ") || "—"}</div>
              </div>
            </div>

            <hr className="my-3" />
            <h6 className="fw-bold mb-2">My Onboarding Checklist</h6>
            {(data.onboarding_tasks || []).map((t: any) => (
              <div key={t.id} className="d-flex justify-content-between py-2 border-bottom small">
                <span>{t.title}</span>
                <StatusBadge status={t.is_completed ? "Active" : "Pending"} />
              </div>
            ))}
            {(!data.onboarding_tasks || data.onboarding_tasks.length === 0) && (
              <div className="text-muted small">No pending onboarding tasks.</div>
            )}
          </div>
        </div>

        {/* Editable Contact & Emergency Contact */}
        <div className="col-lg-6">
          <form onSubmit={handleSave} className="r2s-card p-4 h-100">
            <h6 className="fw-bold mb-3">Contact &amp; Emergency Details</h6>
            <div className="row g-2 mb-2">
              <div className="col-md-6">
                <label className="form-label small fw-medium mb-1">Phone</label>
                <PhoneInput value={phone} onChange={setPhone} />
              </div>
              <div className="col-md-6">
                <label className="form-label small fw-medium mb-1">Personal Email</label>
                <input
                  type="email"
                  className="form-control form-control-sm"
                  value={personalEmail}
                  onChange={(e) => setPersonalEmail(e.target.value)}
                />
              </div>
            </div>
            <div className="mb-3">
              <label className="form-label small fw-medium mb-1">Current Address</label>
              <textarea
                className="form-control form-control-sm"
                rows={2}
                value={address}
                onChange={(e) => setAddress(e.target.value)}
              />
            </div>
            <div className="row g-2 mb-3">
              <div className="col-md-4">
                <label className="form-label small fw-medium mb-1">Emergency Contact</label>
                <input
                  className="form-control form-control-sm"
                  value={emergName}
                  onChange={(e) => setEmergName(e.target.value)}
                />
              </div>
              <div className="col-md-4">
                <label className="form-label small fw-medium mb-1">Emergency Phone</label>
                <input
                  className="form-control form-control-sm"
                  value={emergPhone}
                  onChange={(e) => setEmergPhone(e.target.value)}
                />
              </div>
              <div className="col-md-4">
                <label className="form-label small fw-medium mb-1">Relationship</label>
                <input
                  className="form-control form-control-sm"
                  value={emergRel}
                  onChange={(e) => setEmergRel(e.target.value)}
                />
              </div>
            </div>
            <button type="submit" className="btn btn-sm btn-primary">
              Update Contact Details
            </button>
          </form>
        </div>
      </div>

      {/* My Documents */}
      <div className="r2s-card p-4">
        <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
          <h6 className="fw-bold mb-0 d-flex align-items-center gap-2">
            <FileText size={16} className="text-primary" /> My Documents ({docs.length})
          </h6>
        </div>
        {docMsg && <div className="alert alert-success py-2 small">{docMsg}</div>}
        {docErr && <div className="alert alert-danger py-2 small">{docErr}</div>}

        <form onSubmit={handleUploadDoc} className="row g-2 align-items-end mb-3 pb-3 border-bottom">
          <div className="col-md-3">
            <label className="form-label small mb-1">Document Title *</label>
            <input
              className="form-control form-control-sm"
              placeholder="e.g., Aadhaar / PAN / Degree"
              required
              value={docTitle}
              onChange={(e) => setDocTitle(e.target.value)}
            />
          </div>
          <div className="col-md-3">
            <label className="form-label small mb-1">Category</label>
            <select
              className="form-select form-select-sm"
              value={docCategory}
              onChange={(e) => setDocCategory(e.target.value)}
            >
              <option value="Identity">Identity Proof</option>
              <option value="Education">Education Certificate</option>
              <option value="Experience">Previous Experience</option>
              <option value="Offer/Appointment">Offer / Appointment Letter</option>
              <option value="Salary">Salary / Tax Document</option>
              <option value="Other">Other</option>
            </select>
          </div>
          <div className="col-md-4">
            <label className="form-label small mb-1">File *</label>
            <input
              type="file"
              required
              className="form-control form-control-sm"
              onChange={(e) => setDocFile(e.target.files?.[0] || null)}
            />
          </div>
          <div className="col-md-2">
            <button type="submit" className="btn btn-sm btn-primary w-100 d-inline-flex align-items-center justify-content-center gap-1">
              <Upload size={14} /> Upload
            </button>
          </div>
        </form>

        <div className="table-responsive">
          <table className="table table-sm align-middle mb-0">
            <thead className="table-light">
              <tr>
                <th>Title</th>
                <th>Category</th>
                <th>File</th>
                <th>Verification</th>
                <th>Uploaded On</th>
                <th className="text-end">View</th>
              </tr>
            </thead>
            <tbody>
              {docs.map((d: any) => (
                <tr key={d.id}>
                  <td className="small fw-medium">{d.title}</td>
                  <td className="small">{d.category}</td>
                  <td className="small text-muted">{d.file_name || "—"}</td>
                  <td>
                    <StatusBadge status={d.is_verified ? "Active" : "Pending"} />
                  </td>
                  <td className="small text-muted">
                    {d.created_at ? new Date(d.created_at).toLocaleDateString() : "—"}
                  </td>
                  <td className="text-end">
                    {d.file ? (
                      <a
                        href={d.file}
                        target="_blank"
                        rel="noreferrer"
                        className="btn btn-sm btn-outline-primary py-0 px-2 d-inline-flex align-items-center gap-1"
                      >
                        <ExternalLink size={12} /> Open
                      </a>
                    ) : (
                      "—"
                    )}
                  </td>
                </tr>
              ))}
              {docs.length === 0 && (
                <tr>
                  <td colSpan={6} className="text-center text-muted small py-3">
                    No documents uploaded yet.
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

