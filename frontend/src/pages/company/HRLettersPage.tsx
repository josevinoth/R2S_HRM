import React, { useEffect, useState } from "react";
import { CheckCircle2, FileText, Printer, XCircle } from "lucide-react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";
import { useAuth } from "../../contexts/AuthContext";

function extractBodyParagraphs(rawContent: string): string[] {
  if (!rawContent) return [];
  const lines = rawContent.split(/\r?\n/);
  const startIdx = lines.findIndex((l) => l.trim().startsWith("This is to certify"));
  const endIdx = lines.findIndex((l) => l.trim().startsWith("For "));
  const slice =
    startIdx !== -1
      ? lines.slice(startIdx, endIdx > startIdx ? endIdx : lines.length)
      : lines;
  return slice
    .map((l) => l.trim())
    .filter(
      (l) =>
        l &&
        !l.startsWith("Authorized Signatory") &&
        !l.startsWith("Issued by:")
    );
}

export const HRLettersPage: React.FC<{ mode?: "admin" | "ess" }> = ({ mode = "admin" }) => {
  const { hasPermission } = useAuth();
  const isEssMode = mode === "ess";
  const canViewDirectory = !isEssMode && hasPermission("view_employee");
  const canManageLetters = !isEssMode && hasPermission("edit_employee");
  const [requests, setRequests] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [company, setCompany] = useState<any>(null);
  const [preview, setPreview] = useState<any | null>(null);
  const [letterDate, setLetterDate] = useState<string>(() => new Date().toISOString().slice(0, 10));
  const [includeDateSign, setIncludeDateSign] = useState<boolean>(true);
  const [signatoryName, setSignatoryName] = useState<string>("Authorized Signatory");
  const [signatoryTitle, setSignatoryTitle] = useState<string>("Human Resources Department");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [form, setForm] = useState({
    employee: "",
    letter_type: "Bonafide",
    addressed_to: "To Whomsoever It May Concern",
    purpose: "",
  });

  const loadData = async () => {
    setErr("");
    const calls: Promise<any>[] = [
      api.get("/company/enablement/letters/"),
      api.get("/company/profile/"),
    ];
    if (canViewDirectory) {
      calls.push(api.get("/company/hr/employees/"));
    }
    const results = await Promise.allSettled(calls);
    const [reqOutcome, profOutcome, empOutcome] = results;

    if (reqOutcome.status === "fulfilled") {
      setRequests(reqOutcome.value.data.results || []);
    } else {
      setErr("Failed to load HR letter requests.");
    }

    if (profOutcome.status === "fulfilled") {
      setCompany(profOutcome.value.data.data || null);
    }

    if (empOutcome && empOutcome.status === "fulfilled") {
      setEmployees(empOutcome.value.data.results || []);
    } else {
      setEmployees([]);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const openPreview = (letter: any) => {
    setPreview(letter);
    setLetterDate(letter.issued_date || new Date().toISOString().slice(0, 10));
  };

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
        openPreview(res.data.data);
      }
      await loadData();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || `Failed to ${action} letter request.`);
    }
  };

  const companyDisplayName = company?.legal_company_name || company?.company_name || "Company";
  const companyAddressLine = [
    company?.registered_address,
    company?.city,
    company?.state,
    company?.country,
  ]
    .filter(Boolean)
    .join(", ");
  const companyContactLine = [company?.company_email, company?.company_phone].filter(Boolean).join(" · ");

  return (
    <div>
      <div className="mb-4 r2s-no-print">
        <h4 className="fw-bold mb-1">{isEssMode ? "My HR Letters & Certificates" : "HR Letter Requests & Issuance (HR Admin)"}</h4>
        <p className="text-muted small mb-0">
          {isEssMode
            ? "Request Bonafide, Address Proof, Experience & Salary letters and print issued certificates"
            : "Review employee letter requests, issue official letters, and print company certificates"}
        </p>
      </div>

      {msg && <div className="alert alert-success py-2 small r2s-no-print">{msg}</div>}
      {err && <div className="alert alert-danger py-2 small r2s-no-print">{err}</div>}

      <div className="row g-4">
        <div className="col-lg-4 r2s-no-print">
          <form onSubmit={handleSubmit} className="r2s-card p-3">
            <h6 className="fw-bold mb-3">New Letter Request</h6>
            <div className="row g-2">
              {employees.length > 0 && (
                <div className="col-12">
                  <label className="form-label small mb-1">Employee</label>
                  <select className="form-select form-select-sm" value={form.employee} onChange={(e) => setForm({ ...form, employee: e.target.value })}>
                    <option value="">My Employee Profile / Select Employee</option>
                    {employees.map((emp) => (
                      <option key={emp.id} value={emp.id}>{emp.employee_code} - {emp.full_name}</option>
                    ))}
                  </select>
                </div>
              )}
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

        <div className={preview ? "col-lg-8" : "col-lg-8 r2s-no-print"}>
          <div className="r2s-card p-3 mb-4 r2s-no-print">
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
                      {r.status === "Pending" && canManageLetters && (
                        <div className="btn-group btn-group-sm">
                          <button className="btn btn-outline-success" onClick={() => handleAction(r.id, "issue")} title="Issue Letter">
                            <CheckCircle2 size={14} className="me-1" /> Issue
                          </button>
                          <button className="btn btn-outline-danger" onClick={() => handleAction(r.id, "reject")} title="Reject">
                            <XCircle size={14} />
                          </button>
                        </div>
                      )}
                      {r.status === "Pending" && !canManageLetters && (
                        <span className="small text-muted">Awaiting HR</span>
                      )}
                      {r.status === "Issued" && (
                        <button className="btn btn-sm btn-outline-primary" onClick={() => openPreview(r)}>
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
            <div>
              {/* Print Formatting Options Toolbar (hidden during print) */}
              <div className="r2s-card p-3 mb-3 r2s-no-print">
                <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2 pb-2 border-bottom">
                  <h6 className="fw-bold mb-0">{preview.letter_type} — {preview.request_number}</h6>
                  <div className="d-flex gap-2">
                    <button className="btn btn-sm btn-primary" onClick={() => window.print()}>
                      <Printer size={14} className="me-1" /> Print Official Letter
                    </button>
                    <button className="btn btn-sm btn-outline-secondary" onClick={() => setPreview(null)}>Close</button>
                  </div>
                </div>
                <div className="row g-2 align-items-end">
                  <div className="col-md-3">
                    <label className="form-label small mb-1">Letter Date</label>
                    <input type="date" className="form-control form-control-sm" value={letterDate} onChange={(e) => setLetterDate(e.target.value)} />
                  </div>
                  <div className="col-md-3">
                    <label className="form-label small mb-1">Signatory Name</label>
                    <input className="form-control form-control-sm" value={signatoryName} onChange={(e) => setSignatoryName(e.target.value)} />
                  </div>
                  <div className="col-md-3">
                    <label className="form-label small mb-1">Signatory Title</label>
                    <input className="form-control form-control-sm" value={signatoryTitle} onChange={(e) => setSignatoryTitle(e.target.value)} />
                  </div>
                  <div className="col-md-3">
                    <div className="form-check small mb-1">
                      <input id="toggleDateSign" type="checkbox" className="form-check-input" checked={includeDateSign} onChange={(e) => setIncludeDateSign(e.target.checked)} />
                      <label htmlFor="toggleDateSign" className="form-check-label fw-medium">Include Date &amp; Sign Footer</label>
                    </div>
                  </div>
                </div>
              </div>

              {/* Official Printable A4 Letterhead */}
              <div className="r2s-print-letterhead shadow-sm">
                <div>
                  {/* Page Header: Top-Left Company Logo + Centered Company Name */}
                  <div
                    className="pb-3 mb-4"
                    style={{
                      display: "grid",
                      gridTemplateColumns: "96px 1fr 96px",
                      alignItems: "center",
                      borderBottom: "2px solid #122d42",
                      gap: "12px",
                    }}
                  >
                    <div className="d-flex align-items-center justify-content-start">
                      {company?.company_logo ? (
                        <img
                          src={company.company_logo}
                          alt={companyDisplayName}
                          style={{ maxWidth: 88, maxHeight: 68, objectFit: "contain" }}
                        />
                      ) : (
                        <div
                          className="fw-bold d-flex align-items-center justify-content-center border rounded"
                          style={{ width: 64, height: 64, background: "#f8fafc", color: "#122d42", fontSize: "1.1rem" }}
                        >
                          {companyDisplayName.slice(0, 2).toUpperCase()}
                        </div>
                      )}
                    </div>
                    <div className="text-center">
                      <h4 className="fw-bold mb-1" style={{ color: "#122d42", letterSpacing: "0.02em" }}>
                        {companyDisplayName}
                      </h4>
                      {companyAddressLine && (
                        <div className="small text-muted" style={{ fontSize: "0.8rem" }}>
                          {companyAddressLine}
                        </div>
                      )}
                      {companyContactLine && (
                        <div className="small text-muted" style={{ fontSize: "0.78rem" }}>
                          {companyContactLine}
                        </div>
                      )}
                    </div>
                    <div />
                  </div>

                  {/* Reference & Date Row */}
                  <div className="d-flex justify-content-between align-items-center mb-4 small">
                    <div>
                      <strong>Ref No:</strong> {preview.request_number}
                    </div>
                    <div>
                      <strong>Date:</strong> {letterDate}
                    </div>
                  </div>

                  {/* Addressee & Subject */}
                  <div className="mb-3" style={{ fontSize: "0.98rem" }}>
                    <div className="fw-semibold mb-3">{preview.addressed_to || "To Whomsoever It May Concern"},</div>
                    <div className="fw-bold text-decoration-underline mb-4 text-center" style={{ fontSize: "1.05rem" }}>
                      {preview.letter_type.toUpperCase()}
                    </div>
                  </div>

                  {/* Letter Body */}
                  <div style={{ fontSize: "0.98rem", lineHeight: 1.85 }}>
                    {extractBodyParagraphs(preview.letter_content).map((para, i) => (
                      <p key={i} className="mb-3">
                        {para}
                      </p>
                    ))}
                  </div>
                </div>

                {/* Bottom Date & Signature Footer */}
                {includeDateSign && (
                  <div
                    className="pt-4 mt-5"
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "flex-end",
                      borderTop: "1px solid #cbd5e1",
                    }}
                  >
                    <div style={{ minWidth: 180 }}>
                      <div className="small mb-2">
                        <strong>Place:</strong> {company?.city || "________________"}
                      </div>
                      <div className="small">
                        <strong>Date:</strong> {letterDate}
                      </div>
                    </div>
                    <div className="text-end" style={{ minWidth: 230 }}>
                      <div className="small fw-semibold mb-4">For {companyDisplayName},</div>
                      <div style={{ borderTop: "1px solid #334155", paddingTop: "6px" }}>
                        <div className="small fw-bold">{signatoryName}</div>
                        <div className="text-muted" style={{ fontSize: "0.8rem" }}>
                          {signatoryTitle}
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
