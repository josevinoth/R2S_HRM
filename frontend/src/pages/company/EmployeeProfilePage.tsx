import React, { useCallback, useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Pencil, X } from "lucide-react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";
import { PhoneInput } from "../../components/PhoneInput";

export const EmployeeProfilePage: React.FC = () => {
  const { id } = useParams();
  const [emp, setEmp] = useState<any>(null);
  const [tasks, setTasks] = useState<any[]>([]);
  const [docs, setDocs] = useState<any[]>([]);
  const [events, setEvents] = useState<any[]>([]);
  const [tab, setTab] = useState<"overview" | "personal" | "statutory" | "onboarding" | "documents">("overview");
  const [departments, setDepartments] = useState<any[]>([]);
  const [designations, setDesignations] = useState<any[]>([]);
  const [managers, setManagers] = useState<any[]>([]);

  const [editingTab, setEditingTab] = useState<"overview" | "personal" | "statutory" | null>(null);
  const [editForm, setEditForm] = useState<any>({});

  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [docTitle, setDocTitle] = useState("");
  const [docCategory, setDocCategory] = useState("Identity");
  const [docFile, setDocFile] = useState<File | null>(null);

  const load = useCallback(async () => {
    const [eRes, tRes, dRes, lRes, deptRes, desigRes, empListRes] = await Promise.all([
      api.get(`/company/hr/employees/${id}/`),
      api.get(`/company/hr/employees/${id}/onboarding/`),
      api.get("/company/hr/documents/", { params: { employee: id } }),
      api.get(`/company/hr/employees/${id}/lifecycle/`),
      api.get("/company/hr/departments/"),
      api.get("/company/hr/designations/"),
      api.get("/company/hr/employees/"),
    ]);
    const e = eRes.data;
    setEmp(e);
    setEditForm({
      first_name: e.first_name || "",
      middle_name: e.middle_name || "",
      last_name: e.last_name || "",
      email: e.email || "",
      department: e.department ? String(e.department) : "",
      designation: e.designation ? String(e.designation) : "",
      reporting_manager: e.reporting_manager ? String(e.reporting_manager) : "",
      employment_type: e.employment_type || "Full-Time",
      employment_status: e.employment_status || "Active",
      date_of_joining: e.date_of_joining || "",
      confirmation_date: e.confirmation_date || "",
      phone: e.phone || "",
      personal_email: e.personal_email || "",
      date_of_birth: e.date_of_birth || "",
      gender: e.gender || "",
      marital_status: e.marital_status || "",
      blood_group: e.blood_group || "",
      current_address: e.current_address || "",
      permanent_address: e.permanent_address || "",
      city: e.city || "",
      state: e.state || "",
      pincode: e.pincode || "",
      emergency_contact_name: e.emergency_contact_name || "",
      emergency_contact_phone: e.emergency_contact_phone || "",
      emergency_contact_relation: e.emergency_contact_relation || "",
      pan_number: "",
      uan_number: e.uan_number || "",
      esic_number: e.esic_number || "",
      bank_name: e.bank_name || "",
      bank_account_number: "",
      ifsc_code: e.ifsc_code || "",
    });
    setTasks(tRes.data.results || []);
    setDocs(dRes.data.results || []);
    setEvents(lRes.data.results || []);
    setDepartments(deptRes.data.results || []);
    setDesignations(desigRes.data.results || []);
    setManagers((empListRes.data.results || []).filter((m: any) => String(m.id) !== String(id)));
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  const handleSaveSection = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      let payload: any = {};
      if (editingTab === "overview") {
        payload = {
          first_name: editForm.first_name,
          middle_name: editForm.middle_name,
          last_name: editForm.last_name,
          email: editForm.email,
          department: editForm.department ? Number(editForm.department) : null,
          designation: editForm.designation ? Number(editForm.designation) : null,
          reporting_manager: editForm.reporting_manager ? Number(editForm.reporting_manager) : null,
          employment_type: editForm.employment_type,
          employment_status: editForm.employment_status,
          date_of_joining: editForm.date_of_joining || null,
          confirmation_date: editForm.confirmation_date || null,
        };
      } else if (editingTab === "personal") {
        payload = {
          phone: editForm.phone,
          personal_email: editForm.personal_email,
          date_of_birth: editForm.date_of_birth || null,
          gender: editForm.gender,
          marital_status: editForm.marital_status,
          blood_group: editForm.blood_group,
          current_address: editForm.current_address,
          permanent_address: editForm.permanent_address,
          city: editForm.city,
          state: editForm.state,
          pincode: editForm.pincode,
          emergency_contact_name: editForm.emergency_contact_name,
          emergency_contact_phone: editForm.emergency_contact_phone,
          emergency_contact_relation: editForm.emergency_contact_relation,
        };
      } else if (editingTab === "statutory") {
        payload = {
          uan_number: editForm.uan_number,
          esic_number: editForm.esic_number,
          bank_name: editForm.bank_name,
          ifsc_code: editForm.ifsc_code,
        };
        if (editForm.pan_number.trim()) payload.pan_number = editForm.pan_number.trim().toUpperCase();
        if (editForm.bank_account_number.trim()) payload.bank_account_number = editForm.bank_account_number.trim();
      }

      await api.patch(`/company/hr/employees/${id}/`, payload);
      setEditingTab(null);
      setMsg("Employee details updated and synced successfully.");
      load();
    } catch (error: any) {
      const apiErr = error.response?.data?.error;
      const details = apiErr?.details;
      let detailText = "";
      if (details && typeof details === "object") {
        detailText = Object.entries(details)
          .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(", ") : String(v)}`)
          .join(" | ");
      }
      setErr(
        detailText ||
          apiErr?.message ||
          (error.response?.status >= 500
            ? "Backend server unavailable or restarting. Please retry in a moment."
            : "Failed to update employee details.")
      );
    }
  };

  const toggleTask = async (taskId: number, current: boolean) => {
    await api.patch(`/company/hr/employees/${id}/onboarding/${taskId}/`, { is_completed: !current });
    load();
  };

  const handleLifecycle = async (eventType: string) => {
    const today = new Date().toISOString().slice(0, 10);
    await api.post(`/company/hr/employees/${id}/lifecycle/`, {
      event_type: eventType,
      effective_date: today,
      remarks: `${eventType} recorded via HR Profile`,
    });
    setMsg(`Lifecycle event '${eventType}' recorded.`);
    load();
  };

  const [showEssModal, setShowEssModal] = useState(false);
  const [essPassword, setEssPassword] = useState("");
  const [essInviteUrl, setEssInviteUrl] = useState("");

  const handleProvisionESS = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    setMsg("");
    setErr("");
    setEssInviteUrl("");
    try {
      const res = await api.post(`/company/hr/employees/${id}/create-ess-account/`, {
        password: essPassword,
      });
      setMsg(`ESS account ready for ${res.data.email} (Status: ${res.data.status}).`);
      if (res.data.activation_url) {
        setEssInviteUrl(`${window.location.origin}${res.data.activation_url}`);
      }
      setShowEssModal(false);
      setEssPassword("");
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to provision ESS login.");
    }
  };

  const handleUploadDoc = async (e: React.FormEvent) => {
    e.preventDefault();
    const fd = new FormData();
    fd.append("employee", String(id));
    fd.append("title", docTitle);
    fd.append("category", docCategory);
    if (docFile) fd.append("file", docFile);
    await api.post("/company/hr/documents/", fd, { headers: { "Content-Type": "multipart/form-data" } });
    setDocTitle("");
    setDocFile(null);
    load();
  };

  if (!emp) return <div className="text-center py-5"><div className="spinner-border text-primary" /></div>;

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">{emp.full_name}</h4>
          <span className="text-muted small me-2">{emp.employee_code} · {emp.designation_title || "No Designation"}</span>
          <StatusBadge status={emp.employment_status} />
        </div>
        <div className="d-flex gap-2">
          {!emp.has_ess_account && (
            <button onClick={() => setShowEssModal(true)} className="btn btn-sm btn-outline-primary">
              Enable ESS Login
            </button>
          )}
          {emp.employment_status !== "Active" && (
            <button onClick={() => handleLifecycle("Confirmed")} className="btn btn-sm btn-success">
              Confirm Employee
            </button>
          )}
        </div>
      </div>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {essInviteUrl && (
        <div className="alert alert-info py-2 small">
          Activation Link (copy &amp; share with employee):{" "}
          <code className="user-select-all">{essInviteUrl}</code>
        </div>
      )}
      {showEssModal && (
        <form onSubmit={handleProvisionESS} className="r2s-card p-3 mb-3 border border-primary-subtle">
          <div className="row g-2 align-items-end">
            <div className="col-md-6">
              <label className="form-label small fw-semibold mb-1">
                Initial ESS Password (Optional — leave blank to generate activation link)
              </label>
              <input
                type="password"
                minLength={8}
                className="form-control form-control-sm"
                placeholder="Min 8 chars for immediate activation"
                value={essPassword}
                onChange={(e) => setEssPassword(e.target.value)}
              />
            </div>
            <div className="col-md-3">
              <button type="submit" className="btn btn-sm btn-primary w-100">Activate / Provision ESS</button>
            </div>
            <div className="col-md-3">
              <button type="button" className="btn btn-sm btn-outline-secondary w-100" onClick={() => setShowEssModal(false)}>Cancel</button>
            </div>
          </div>
        </form>
      )}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      <ul className="nav nav-tabs mb-3">
        {[
          { key: "overview", label: "Employment" },
          { key: "personal", label: "Personal & Emergency" },
          { key: "statutory", label: "Statutory & Bank" },
          { key: "onboarding", label: `Onboarding (${tasks.filter((t) => t.is_completed).length}/${tasks.length})` },
          { key: "documents", label: "Documents & Lifecycle" },
        ].map((t) => (
          <li className="nav-item" key={t.key}>
            <button
              className={`nav-link ${tab === t.key ? "active fw-semibold" : ""}`}
              onClick={() => { setTab(t.key as any); setEditingTab(null); }}
            >
              {t.label}
            </button>
          </li>
        ))}
      </ul>

      <div className="r2s-card p-4">
        {tab === "overview" && (
          <div>
            <div className="d-flex justify-content-end mb-3">
              <button
                onClick={() => setEditingTab(editingTab === "overview" ? null : "overview")}
                className="btn btn-sm btn-outline-primary d-flex align-items-center gap-1"
              >
                {editingTab === "overview" ? <><X size={14} /> Cancel</> : <><Pencil size={14} /> Edit Employment Details</>}
              </button>
            </div>
            {editingTab === "overview" ? (
              <form onSubmit={handleSaveSection} className="row g-3">
                <div className="col-md-3">
                  <label className="form-label small fw-medium">First Name *</label>
                  <input className="form-control form-control-sm" required value={editForm.first_name} onChange={(e) => setEditForm({ ...editForm, first_name: e.target.value })} />
                </div>
                <div className="col-md-3">
                  <label className="form-label small fw-medium">Middle Name</label>
                  <input className="form-control form-control-sm" value={editForm.middle_name} onChange={(e) => setEditForm({ ...editForm, middle_name: e.target.value })} />
                </div>
                <div className="col-md-3">
                  <label className="form-label small fw-medium">Last Name *</label>
                  <input className="form-control form-control-sm" required value={editForm.last_name} onChange={(e) => setEditForm({ ...editForm, last_name: e.target.value })} />
                </div>
                <div className="col-md-3">
                  <label className="form-label small fw-medium">Work Email *</label>
                  <input type="email" className="form-control form-control-sm" required value={editForm.email} onChange={(e) => setEditForm({ ...editForm, email: e.target.value })} />
                </div>
                <div className="col-md-4">
                  <label className="form-label small fw-medium">Department</label>
                  <select className="form-select form-select-sm" value={editForm.department} onChange={(e) => setEditForm({ ...editForm, department: e.target.value })}>
                    <option value="">None (Delinked)</option>
                    {departments.map((d) => <option key={d.id} value={d.id}>{d.name} ({d.code})</option>)}
                  </select>
                </div>
                <div className="col-md-4">
                  <label className="form-label small fw-medium">Designation</label>
                  <select className="form-select form-select-sm" value={editForm.designation} onChange={(e) => setEditForm({ ...editForm, designation: e.target.value })}>
                    <option value="">None (Delinked)</option>
                    {designations.map((d) => <option key={d.id} value={d.id}>{d.title} ({d.code})</option>)}
                  </select>
                </div>
                <div className="col-md-4">
                  <label className="form-label small fw-medium">Reporting Manager</label>
                  <select className="form-select form-select-sm" value={editForm.reporting_manager} onChange={(e) => setEditForm({ ...editForm, reporting_manager: e.target.value })}>
                    <option value="">None</option>
                    {managers.map((m) => <option key={m.id} value={m.id}>{m.full_name} ({m.employee_code})</option>)}
                  </select>
                </div>
                <div className="col-md-3">
                  <label className="form-label small fw-medium">Employment Type</label>
                  <select className="form-select form-select-sm" value={editForm.employment_type} onChange={(e) => setEditForm({ ...editForm, employment_type: e.target.value })}>
                    <option value="Full-Time">Full-Time</option>
                    <option value="Part-Time">Part-Time</option>
                    <option value="Contract">Contract</option>
                    <option value="Intern">Intern</option>
                    <option value="Consultant">Consultant</option>
                  </select>
                </div>
                <div className="col-md-3">
                  <label className="form-label small fw-medium">Employment Status</label>
                  <select className="form-select form-select-sm" value={editForm.employment_status} onChange={(e) => setEditForm({ ...editForm, employment_status: e.target.value })}>
                    <option value="Draft">Draft</option>
                    <option value="Onboarding">Onboarding</option>
                    <option value="Probation">Probation</option>
                    <option value="Active">Active</option>
                    <option value="Notice Period">Notice Period</option>
                    <option value="Inactive">Inactive</option>
                    <option value="Terminated">Terminated</option>
                  </select>
                </div>
                <div className="col-md-3">
                  <label className="form-label small fw-medium">Date of Joining</label>
                  <input type="date" className="form-control form-control-sm" value={editForm.date_of_joining} onChange={(e) => setEditForm({ ...editForm, date_of_joining: e.target.value })} />
                </div>
                <div className="col-md-3">
                  <label className="form-label small fw-medium">Confirmation Date</label>
                  <input type="date" className="form-control form-control-sm" value={editForm.confirmation_date} onChange={(e) => setEditForm({ ...editForm, confirmation_date: e.target.value })} />
                </div>
                <div className="col-12">
                  <button type="submit" className="btn btn-sm btn-primary px-4">Save Employment Details</button>
                </div>
              </form>
            ) : (
              <div className="row g-3 small">
                <div className="col-md-4"><strong>Work Email:</strong> {emp.email}</div>
                <div className="col-md-4"><strong>Department:</strong> {emp.department_name || "—"}</div>
                <div className="col-md-4"><strong>Designation:</strong> {emp.designation_title || "—"}</div>
                <div className="col-md-4"><strong>Reporting Manager:</strong> {emp.manager_name || "—"}</div>
                <div className="col-md-4"><strong>Employment Type:</strong> {emp.employment_type}</div>
                <div className="col-md-4"><strong>Date of Joining:</strong> {emp.date_of_joining || "—"}</div>
                <div className="col-md-4"><strong>Confirmation Date:</strong> {emp.confirmation_date || "—"}</div>
                <div className="col-md-4"><strong>ESS Login Enabled:</strong> {emp.has_ess_account ? "Yes" : "No"}</div>
              </div>
            )}
          </div>
        )}

        {tab === "personal" && (
          <div>
            <div className="d-flex justify-content-end mb-3">
              <button
                onClick={() => setEditingTab(editingTab === "personal" ? null : "personal")}
                className="btn btn-sm btn-outline-primary d-flex align-items-center gap-1"
              >
                {editingTab === "personal" ? <><X size={14} /> Cancel</> : <><Pencil size={14} /> Edit Personal &amp; Emergency</>}
              </button>
            </div>
            {editingTab === "personal" ? (
              <form onSubmit={handleSaveSection} className="row g-3">
                <div className="col-md-4">
                  <label className="form-label small fw-medium">Phone</label>
                  <PhoneInput size="sm" value={editForm.phone} onChange={(val) => setEditForm({ ...editForm, phone: val })} />
                </div>
                <div className="col-md-4">
                  <label className="form-label small fw-medium">Personal Email</label>
                  <input type="email" className="form-control form-control-sm" value={editForm.personal_email} onChange={(e) => setEditForm({ ...editForm, personal_email: e.target.value })} />
                </div>
                <div className="col-md-4">
                  <label className="form-label small fw-medium">Date of Birth</label>
                  <input type="date" className="form-control form-control-sm" value={editForm.date_of_birth} onChange={(e) => setEditForm({ ...editForm, date_of_birth: e.target.value })} />
                </div>
                <div className="col-md-4">
                  <label className="form-label small fw-medium">Gender</label>
                  <select className="form-select form-select-sm" value={editForm.gender} onChange={(e) => setEditForm({ ...editForm, gender: e.target.value })}>
                    <option value="">Select</option>
                    <option value="Male">Male</option>
                    <option value="Female">Female</option>
                    <option value="Other">Other</option>
                    <option value="Prefer not to say">Prefer not to say</option>
                  </select>
                </div>
                <div className="col-md-4">
                  <label className="form-label small fw-medium">Marital Status</label>
                  <input className="form-control form-control-sm" value={editForm.marital_status} onChange={(e) => setEditForm({ ...editForm, marital_status: e.target.value })} />
                </div>
                <div className="col-md-4">
                  <label className="form-label small fw-medium">Blood Group</label>
                  <input className="form-control form-control-sm" value={editForm.blood_group} onChange={(e) => setEditForm({ ...editForm, blood_group: e.target.value })} />
                </div>
                <div className="col-md-4">
                  <label className="form-label small fw-medium">Emergency Contact Name</label>
                  <input className="form-control form-control-sm" value={editForm.emergency_contact_name} onChange={(e) => setEditForm({ ...editForm, emergency_contact_name: e.target.value })} />
                </div>
                <div className="col-md-4">
                  <label className="form-label small fw-medium">Emergency Phone</label>
                  <PhoneInput size="sm" value={editForm.emergency_contact_phone} onChange={(val) => setEditForm({ ...editForm, emergency_contact_phone: val })} />
                </div>
                <div className="col-md-4">
                  <label className="form-label small fw-medium">Relation</label>
                  <input className="form-control form-control-sm" value={editForm.emergency_contact_relation} onChange={(e) => setEditForm({ ...editForm, emergency_contact_relation: e.target.value })} />
                </div>
                <div className="col-md-4">
                  <label className="form-label small fw-medium">City</label>
                  <input className="form-control form-control-sm" value={editForm.city} onChange={(e) => setEditForm({ ...editForm, city: e.target.value })} />
                </div>
                <div className="col-md-4">
                  <label className="form-label small fw-medium">State</label>
                  <input className="form-control form-control-sm" value={editForm.state} onChange={(e) => setEditForm({ ...editForm, state: e.target.value })} />
                </div>
                <div className="col-md-4">
                  <label className="form-label small fw-medium">Pincode</label>
                  <input className="form-control form-control-sm" value={editForm.pincode} onChange={(e) => setEditForm({ ...editForm, pincode: e.target.value })} />
                </div>
                <div className="col-12">
                  <label className="form-label small fw-medium">Current Address</label>
                  <textarea rows={2} className="form-control form-control-sm" value={editForm.current_address} onChange={(e) => setEditForm({ ...editForm, current_address: e.target.value })} />
                </div>
                <div className="col-12">
                  <button type="submit" className="btn btn-sm btn-primary px-4">Save Personal Details</button>
                </div>
              </form>
            ) : (
              <div className="row g-3 small">
                <div className="col-md-4"><strong>Phone:</strong> {emp.phone || "—"}</div>
                <div className="col-md-4"><strong>Personal Email:</strong> {emp.personal_email || "—"}</div>
                <div className="col-md-4"><strong>Date of Birth:</strong> {emp.date_of_birth || "—"}</div>
                <div className="col-md-4"><strong>Gender:</strong> {emp.gender || "—"}</div>
                <div className="col-md-4"><strong>Marital Status:</strong> {emp.marital_status || "—"}</div>
                <div className="col-md-4"><strong>Blood Group:</strong> {emp.blood_group || "—"}</div>
                <div className="col-md-4"><strong>Emergency Contact:</strong> {emp.emergency_contact_name || "—"}</div>
                <div className="col-md-4"><strong>Emergency Phone:</strong> {emp.emergency_contact_phone || "—"}</div>
                <div className="col-md-4"><strong>Relation:</strong> {emp.emergency_contact_relation || "—"}</div>
                <div className="col-12"><strong>Current Address:</strong> {emp.current_address || "—"}</div>
              </div>
            )}
          </div>
        )}

        {tab === "statutory" && (
          <div>
            <div className="d-flex justify-content-end mb-3">
              <button
                onClick={() => setEditingTab(editingTab === "statutory" ? null : "statutory")}
                className="btn btn-sm btn-outline-primary d-flex align-items-center gap-1"
              >
                {editingTab === "statutory" ? <><X size={14} /> Cancel</> : <><Pencil size={14} /> Edit Statutory &amp; Bank</>}
              </button>
            </div>
            {editingTab === "statutory" ? (
              <form onSubmit={handleSaveSection} className="row g-3">
                <div className="col-md-4">
                  <label className="form-label small fw-medium">PAN Number (leave blank to keep existing)</label>
                  <input className="form-control form-control-sm" placeholder={emp.masked_pan || "ABCDE1234F"} value={editForm.pan_number} onChange={(e) => setEditForm({ ...editForm, pan_number: e.target.value })} />
                </div>
                <div className="col-md-4">
                  <label className="form-label small fw-medium">UAN Number</label>
                  <input className="form-control form-control-sm" value={editForm.uan_number} onChange={(e) => setEditForm({ ...editForm, uan_number: e.target.value })} />
                </div>
                <div className="col-md-4">
                  <label className="form-label small fw-medium">ESIC Number</label>
                  <input className="form-control form-control-sm" value={editForm.esic_number} onChange={(e) => setEditForm({ ...editForm, esic_number: e.target.value })} />
                </div>
                <div className="col-md-4">
                  <label className="form-label small fw-medium">Bank Name</label>
                  <input className="form-control form-control-sm" value={editForm.bank_name} onChange={(e) => setEditForm({ ...editForm, bank_name: e.target.value })} />
                </div>
                <div className="col-md-4">
                  <label className="form-label small fw-medium">Bank Account Number (leave blank to keep)</label>
                  <input className="form-control form-control-sm" placeholder={emp.masked_bank_account || "Account number"} value={editForm.bank_account_number} onChange={(e) => setEditForm({ ...editForm, bank_account_number: e.target.value })} />
                </div>
                <div className="col-md-4">
                  <label className="form-label small fw-medium">IFSC Code</label>
                  <input className="form-control form-control-sm" value={editForm.ifsc_code} onChange={(e) => setEditForm({ ...editForm, ifsc_code: e.target.value.toUpperCase() })} />
                </div>
                <div className="col-12">
                  <button type="submit" className="btn btn-sm btn-primary px-4">Save Statutory &amp; Bank Details</button>
                </div>
              </form>
            ) : (
              <div className="row g-3 small">
                <div className="col-md-4"><strong>PAN (Masked):</strong> {emp.masked_pan || "—"}</div>
                <div className="col-md-4"><strong>UAN:</strong> {emp.uan_number || "—"}</div>
                <div className="col-md-4"><strong>ESIC:</strong> {emp.esic_number || "—"}</div>
                <div className="col-md-4"><strong>Bank Name:</strong> {emp.bank_name || "—"}</div>
                <div className="col-md-4"><strong>Account (Masked):</strong> {emp.masked_bank_account || "—"}</div>
                <div className="col-md-4"><strong>IFSC:</strong> {emp.ifsc_code || "—"}</div>
              </div>
            )}
          </div>
        )}

        {tab === "onboarding" && (
          <div className="list-group list-group-flush">
            {tasks.map((t) => (
              <label key={t.id} className="list-group-item d-flex align-items-center gap-3 cursor-pointer">
                <input type="checkbox" className="form-check-input mt-0" checked={t.is_completed} onChange={() => toggleTask(t.id, t.is_completed)} />
                <div className="flex-grow-1">
                  <div className={`small fw-medium ${t.is_completed ? "text-decoration-line-through text-muted" : ""}`}>{t.title}</div>
                  <div className="text-muted" style={{ fontSize: "0.75rem" }}>{t.category} · Due {t.due_date || "—"}</div>
                </div>
              </label>
            ))}
            {tasks.length === 0 && <div className="text-muted small">No onboarding tasks assigned.</div>}
          </div>
        )}

        {tab === "documents" && (
          <div>
            <form onSubmit={handleUploadDoc} className="row g-2 mb-4 pb-3 border-bottom">
              <div className="col-md-4">
                <input className="form-control form-control-sm" placeholder="Document Title" required value={docTitle} onChange={(e) => setDocTitle(e.target.value)} />
              </div>
              <div className="col-md-3">
                <select className="form-select form-select-sm" value={docCategory} onChange={(e) => setDocCategory(e.target.value)}>
                  <option value="Identity">Identity</option>
                  <option value="Offer Letter">Offer Letter</option>
                  <option value="Education">Education</option>
                  <option value="Tax">Tax</option>
                </select>
              </div>
              <div className="col-md-3">
                <input type="file" className="form-control form-control-sm" onChange={(e) => setDocFile(e.target.files?.[0] || null)} />
              </div>
              <div className="col-md-2">
                <button type="submit" className="btn btn-sm btn-primary w-100">Upload</button>
              </div>
            </form>

            <h6 className="fw-bold small mb-2">Uploaded Documents</h6>
            <table className="table table-sm mb-4">
              <thead className="table-light"><tr><th>Title</th><th>Category</th><th>Verified</th></tr></thead>
              <tbody>
                {docs.map((d) => (
                  <tr key={d.id}>
                    <td className="small">{d.title}</td>
                    <td className="small">{d.category}</td>
                    <td className="small">{d.is_verified ? "Verified" : "Pending"}</td>
                  </tr>
                ))}
                {docs.length === 0 && <tr><td colSpan={3} className="text-muted small">No documents yet.</td></tr>}
              </tbody>
            </table>

            <h6 className="fw-bold small mb-2">Lifecycle History</h6>
            <table className="table table-sm mb-0">
              <thead className="table-light"><tr><th>Event</th><th>Effective Date</th><th>Remarks</th></tr></thead>
              <tbody>
                {events.map((ev) => (
                  <tr key={ev.id}>
                    <td className="small fw-medium">{ev.event_type}</td>
                    <td className="small">{ev.effective_date}</td>
                    <td className="small text-muted">{ev.remarks}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
