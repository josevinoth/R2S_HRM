import React, { useCallback, useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";

export const EmployeeProfilePage: React.FC = () => {
  const { id } = useParams();
  const [emp, setEmp] = useState<any>(null);
  const [tasks, setTasks] = useState<any[]>([]);
  const [docs, setDocs] = useState<any[]>([]);
  const [events, setEvents] = useState<any[]>([]);
  const [tab, setTab] = useState<"overview" | "personal" | "statutory" | "onboarding" | "documents">("overview");
  const [msg, setMsg] = useState("");
  const [docTitle, setDocTitle] = useState("");
  const [docCategory, setDocCategory] = useState("Identity");
  const [docFile, setDocFile] = useState<File | null>(null);

  const load = useCallback(async () => {
    const [eRes, tRes, dRes, lRes] = await Promise.all([
      api.get(`/company/hr/employees/${id}/`),
      api.get(`/company/hr/employees/${id}/onboarding/`),
      api.get("/company/hr/documents/", { params: { employee: id } }),
      api.get(`/company/hr/employees/${id}/lifecycle/`),
    ]);
    setEmp(eRes.data);
    setTasks(tRes.data.results || []);
    setDocs(dRes.data.results || []);
    setEvents(lRes.data.results || []);
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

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

  const handleProvisionESS = async () => {
    const res = await api.post(`/company/hr/employees/${id}/create-ess-account/`);
    setMsg(`ESS account provisioned for ${res.data.email} (Status: ${res.data.status}).`);
    load();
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
            <button onClick={handleProvisionESS} className="btn btn-sm btn-outline-primary">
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

      <ul className="nav nav-tabs mb-3">
        {[
          { key: "overview", label: "Employment" },
          { key: "personal", label: "Personal & Emergency" },
          { key: "statutory", label: "Statutory & Bank" },
          { key: "onboarding", label: `Onboarding (${tasks.filter((t) => t.is_completed).length}/${tasks.length})` },
          { key: "documents", label: "Documents & Lifecycle" },
        ].map((t) => (
          <li className="nav-item" key={t.key}>
            <button className={`nav-link ${tab === t.key ? "active fw-semibold" : ""}`} onClick={() => setTab(t.key as any)}>
              {t.label}
            </button>
          </li>
        ))}
      </ul>

      <div className="r2s-card p-4">
        {tab === "overview" && (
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

        {tab === "personal" && (
          <div className="row g-3 small">
            <div className="col-md-4"><strong>Phone:</strong> {emp.phone || "—"}</div>
            <div className="col-md-4"><strong>Personal Email:</strong> {emp.personal_email || "—"}</div>
            <div className="col-md-4"><strong>Gender:</strong> {emp.gender || "—"}</div>
            <div className="col-md-4"><strong>Emergency Contact:</strong> {emp.emergency_contact_name || "—"}</div>
            <div className="col-md-4"><strong>Emergency Phone:</strong> {emp.emergency_contact_phone || "—"}</div>
            <div className="col-md-4"><strong>Relation:</strong> {emp.emergency_contact_relation || "—"}</div>
            <div className="col-12"><strong>Current Address:</strong> {emp.current_address || "—"}</div>
          </div>
        )}

        {tab === "statutory" && (
          <div className="row g-3 small">
            <div className="col-md-4"><strong>PAN (Masked):</strong> {emp.masked_pan || "—"}</div>
            <div className="col-md-4"><strong>UAN:</strong> {emp.uan_number || "—"}</div>
            <div className="col-md-4"><strong>ESIC:</strong> {emp.esic_number || "—"}</div>
            <div className="col-md-4"><strong>Bank Name:</strong> {emp.bank_name || "—"}</div>
            <div className="col-md-4"><strong>Account (Masked):</strong> {emp.masked_bank_account || "—"}</div>
            <div className="col-md-4"><strong>IFSC:</strong> {emp.ifsc_code || "—"}</div>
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
