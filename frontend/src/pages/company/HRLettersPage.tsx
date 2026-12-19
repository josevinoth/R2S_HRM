import React, { useEffect, useState } from "react";
import { CheckCircle2, FileText, Printer, XCircle } from "lucide-react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";

export const HRLettersPage: React.FC = () => {
  const [requests, setRequests] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [preview, setPreview] = useState<any | null>(null);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [form, setForm] = useState({
    employee: "",
    letter_type: "Bonafide",
    addressed_to: "To Whomsoever It May Concern",
    purpose: "",
  });

  const loadData = async () => {
    try {
      const [reqRes, empRes] = await Promise.all([
        api.get("/company/enablement/letters/"),
        api.get("/company/hr/employees/"),
      ]);
      setRequests(reqRes.data.results || []);
      setEmployees(empRes.data.results || []);
    } catch {
      setErr("Failed to load HR letter requests.");
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      await api.post("/company/enablement/letters/", {
        ...form,
        employee: form.employee ? Number(form.employee) : undefined,
      });
      setMsg("HR letter request submitted.");
      setForm({ employee: "", letter_type: "Bonafide", addressed_to: "To Whomsoever It May Concern", purpose: "" });
      await loadData();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to submit letter request.");
    }
  };

  const handleAction = async (id: number, action: "issue" | "reject") => {
    setMsg("");
    setErr("");
    try {
      const res = await api.post(`/company/enablement/letters/${id}/${action}/`, {});
      setMsg(action === "issue" ? "Official letter issued." : "Request rejected.");
      if (action === "issue" && res.data.data) {
        setPreview(res.data.data);
      }
      await loadData();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || `Failed to ${action} letter request.`);
    }
  };

  return (
    <div>
      <div className="mb-4">
        <h4 className="fw-bold mb-1">HR Letter Requests &amp; Certificates</h4>
        <p className="text-muted small mb-0">Request, issue, and print Bonafide, Address Proof, Experience, and Salary letters</p>
      </div>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      <div className="row g-4">
        <div className="col-lg-4">
          <form onSubmit={handleSubmit} className="r2s-card p-3">
            <h6 className="fw-bold mb-3">New Letter Request</h6>
            <div className="row g-2">
              <div className="col-12">
                <label className="form-label small mb-1">Employee</label>
                <select className="form-select form-select-sm" value={form.employee} onChange={(e) => setForm({ ...form, employee: e.target.value })}>
                  <option value="">My Employee Profile / Select Employee</option>
                  {employees.map((emp) => (
                    <option key={emp.id} value={emp.id}>{emp.employee_code} - {emp.full_name}</option>
                  ))}
                </select>
              </div>
              <div className="col-12">
                <label className="form-label small mb-1">Letter Type</label>
                <select className="form-select form-select-sm" value={form.letter_type} onChange={(e) => setForm({ ...form, letter_type: e.target.value })}>
                  {["Bonafide", "Address Proof", "Experience Letter", "Salary Certificate", "Employment Verification"].map((t) => (
                    <option key={t} value={t}>{t}</option>
                  ))}
                </select>
              </div>
              <div className="col-12">
                <label className="form-label small mb-1">Addressed To</label>
                <input className="form-control form-control-sm" value={form.addressed_to} onChange={(e) => setForm({ ...form, addressed_to: e.target.value })} />
              </div>
              <div className="col-12">
                <label className="form-label small mb-1">Purpose *</label>
                <textarea className="form-control form-control-sm" rows={3} required placeholder="e.g., Bank loan verification / Visa application" value={form.purpose} onChange={(e) => setForm({ ...form, purpose: e.target.value })} />
              </div>
              <div className="col-12">
                <button type="submit" className="btn btn-sm btn-primary w-100">
                  <FileText size={15} className="me-1" /> Submit Request
                </button>
              </div>
            </div>
          </form>
        </div>

        <div className="col-lg-8">
          <div className="r2s-card p-3 mb-4">
            <table className="table table-sm align-middle mb-0">
              <thead className="table-light">
                <tr>
                  <th>Req #</th>
                  <th>Employee</th>
                  <th>Letter Type</th>
                  <th>Status</th>
                  <th className="text-end">Actions</th>
                </tr>
              </thead>
              <tbody>
                {requests.map((r) => (
                  <tr key={r.id}>
                    <td className="small font-monospace fw-semibold">{r.request_number}</td>
                    <td className="small">
                      <div>{r.employee_name}</div>
                      <div className="text-muted" style={{ fontSize: "0.75rem" }}>{r.purpose}</div>
                    </td>
                    <td className="small">{r.letter_type}</td>
                    <td><StatusBadge status={r.status} /></td>
                    <td className="text-end">
                      {r.status === "Pending" && (
                        <div className="btn-group btn-group-sm">
                          <button className="btn btn-outline-success" onClick={() => handleAction(r.id, "issue")} title="Issue Letter">
                            <CheckCircle2 size={14} className="me-1" /> Issue
                          </button>
                          <button className="btn btn-outline-danger" onClick={() => handleAction(r.id, "reject")} title="Reject">
                            <XCircle size={14} />
                          </button>
                        </div>
                      )}
                      {r.status === "Issued" && (
                        <button className="btn btn-sm btn-outline-primary" onClick={() => setPreview(r)}>
                          <Printer size={14} className="me-1" /> View / Print
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
                {requests.length === 0 && (
                  <tr><td colSpan={5} className="text-center py-4 text-muted small">No HR letter requests yet.</td></tr>
                )}
              </tbody>
            </table>
          </div>

          {preview && (
            <div className="r2s-card p-4 border border-primary-subtle">
              <div className="d-flex justify-content-between align-items-center mb-3 pb-2 border-bottom">
                <h6 className="fw-bold mb-0">{preview.letter_type} — {preview.request_number}</h6>
                <div className="d-flex gap-2">
                  <button className="btn btn-sm btn-primary" onClick={() => window.print()}>
                    <Printer size={14} className="me-1" /> Print
                  </button>
                  <button className="btn btn-sm btn-outline-secondary" onClick={() => setPreview(null)}>Close</button>
                </div>
              </div>
              <pre className="mb-0 small" style={{ whiteSpace: "pre-wrap", fontFamily: "inherit", lineHeight: 1.7 }}>
                {preview.letter_content}
              </pre>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
