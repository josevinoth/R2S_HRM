import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { CheckCircle2, FileCheck, Printer, XCircle } from "lucide-react";
import api from "../../services/api";
import r2sLogo from "../../assets/r2s-wordmark.svg";

export const OfferAcceptancePage: React.FC = () => {
  const [params] = useSearchParams();
  const token = params.get("token") || "";
  const [offer, setOffer] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [signatureName, setSignatureName] = useState("");
  const [remarks, setRemarks] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const loadOffer = async () => {
    if (!token) {
      setErr("Missing offer token in link.");
      setLoading(false);
      return;
    }
    setLoading(true);
    setErr("");
    try {
      const res = await api.get(`/public/offers/${token}/`);
      setOffer(res.data.data);
      if (res.data.data?.candidate?.full_name) {
        setSignatureName(res.data.data.candidate.full_name);
      }
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Invalid or expired offer link.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadOffer();
  }, [token]);

  const submitDecision = async (decision: "Accepted" | "Declined") => {
    setErr("");
    setMsg("");
    if (decision === "Accepted" && !signatureName.trim()) {
      setErr("Please type your full name as your acceptance signature.");
      return;
    }
    setSubmitting(true);
    try {
      const res = await api.post(`/public/offers/${token}/respond/`, {
        decision,
        signature_name: signatureName.trim(),
        remarks: remarks.trim(),
      });
      setOffer(res.data.data);
      setMsg(res.data.message);
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to record your response.");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="min-vh-100 d-flex align-items-center justify-content-center" style={{ background: "#f1f5f9" }}>
        <div className="spinner-border text-primary" />
      </div>
    );
  }

  return (
    <div className="min-vh-100 py-4 px-3" style={{ background: "#f1f5f9" }}>
      <div className="container" style={{ maxWidth: 900 }}>
        <div className="d-flex justify-content-between align-items-center mb-3 r2s-no-print">
          <div className="d-flex align-items-center gap-2">
            <img src={r2sLogo} alt="R2S" style={{ height: 28 }} />
            <span className="small text-muted fw-medium">Candidate Offer Portal</span>
          </div>
          {offer && (
            <button type="button" className="btn btn-sm btn-outline-primary d-inline-flex align-items-center gap-1" onClick={() => window.print()}>
              <Printer size={14} /> Print Offer Letter
            </button>
          )}
        </div>

        {err && !offer && (
          <div className="card border-0 shadow-sm p-5 text-center">
            <h5 className="fw-bold text-danger mb-2">Offer Unavailable</h5>
            <p className="text-muted small mb-0">{err}</p>
          </div>
        )}

        {offer && (
          <div className="r2s-print-letterhead shadow-sm">
            {/* Company Header */}
            <div
              className="pb-3 mb-4"
              style={{
                display: "grid",
                gridTemplateColumns: "92px 1fr 92px",
                alignItems: "center",
                borderBottom: "2px solid #122d42",
                gap: "12px",
              }}
            >
              <div>
                {offer.company?.logo ? (
                  <img src={offer.company.logo} alt={offer.company.name} style={{ maxWidth: 84, maxHeight: 64, objectFit: "contain" }} />
                ) : (
                  <div
                    className="fw-bold d-flex align-items-center justify-content-center border rounded"
                    style={{ width: 60, height: 60, background: "#f8fafc", color: "#122d42", fontSize: "1.05rem" }}
                  >
                    {(offer.company?.name || "CO").slice(0, 2).toUpperCase()}
                  </div>
                )}
              </div>
              <div className="text-center">
                <h4 className="fw-bold mb-1" style={{ color: "#122d42" }}>{offer.company?.legal_name || offer.company?.name}</h4>
                {offer.company?.address && <div className="small text-muted">{offer.company.address}</div>}
                {offer.company?.email && <div className="small text-muted">{offer.company.email}</div>}
              </div>
              <div />
            </div>

            <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4 small">
              <div><strong>Offer Ref:</strong> {offer.offer_number}</div>
              <div>
                <strong>Status:</strong>{" "}
                <span className={`badge ${offer.status === "Accepted" ? "bg-success" : offer.status === "Declined" ? "bg-danger" : "bg-primary"}`}>
                  {offer.status}
                </span>
              </div>
              <div><strong>Valid Until:</strong> {offer.role?.offer_valid_until}</div>
            </div>

            {msg && <div className="alert alert-success py-2 small r2s-no-print">{msg}</div>}
            {err && <div className="alert alert-danger py-2 small r2s-no-print">{err}</div>}

            <h5 className="fw-bold text-center text-decoration-underline mb-4">OFFER OF EMPLOYMENT</h5>

            <p style={{ lineHeight: 1.75 }}>
              Dear <strong>{offer.candidate?.full_name}</strong>,
            </p>
            <p style={{ lineHeight: 1.75 }}>
              We are pleased to offer you the position of <strong>{offer.role?.title}</strong>
              {offer.role?.designation && offer.role.designation !== offer.role.title ? ` (${offer.role.designation})` : ""} in the{" "}
              <strong>{offer.role?.department}</strong> department at <strong>{offer.company?.name}</strong>.
            </p>

            <div className="row g-2 mb-4 small">
              <div className="col-md-4"><strong>Employment Type:</strong> {offer.role?.employment_type}</div>
              <div className="col-md-4"><strong>Work Location:</strong> {offer.role?.work_location}</div>
              <div className="col-md-4"><strong>Joining Date:</strong> {offer.role?.proposed_joining_date}</div>
              <div className="col-md-4"><strong>Probation Period:</strong> {offer.role?.probation_months} months</div>
              <div className="col-md-4"><strong>Notice Period:</strong> {offer.role?.notice_period_days} days</div>
              <div className="col-md-4"><strong>Work State / Tax:</strong> {offer.compensation?.work_state} ({offer.compensation?.tax_regime} Regime)</div>
            </div>

            <h6 className="fw-bold mb-2">Compensation &amp; Benefits Schedule (INR)</h6>
            <table className="table table-sm table-bordered mb-3 small">
              <thead className="table-light">
                <tr>
                  <th>Salary Component</th>
                  <th className="text-end">Monthly (₹)</th>
                  <th className="text-end">Annual (₹)</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>Basic Salary</td>
                  <td className="text-end">₹{Number(offer.compensation.basic_monthly).toLocaleString("en-IN", { minimumFractionDigits: 2 })}</td>
                  <td className="text-end">₹{(Number(offer.compensation.basic_monthly) * 12).toLocaleString("en-IN", { minimumFractionDigits: 2 })}</td>
                </tr>
                <tr>
                  <td>House Rent Allowance (HRA)</td>
                  <td className="text-end">₹{Number(offer.compensation.hra_monthly).toLocaleString("en-IN", { minimumFractionDigits: 2 })}</td>
                  <td className="text-end">₹{(Number(offer.compensation.hra_monthly) * 12).toLocaleString("en-IN", { minimumFractionDigits: 2 })}</td>
                </tr>
                <tr>
                  <td>Conveyance Allowance</td>
                  <td className="text-end">₹{Number(offer.compensation.conveyance_monthly).toLocaleString("en-IN", { minimumFractionDigits: 2 })}</td>
                  <td className="text-end">₹{(Number(offer.compensation.conveyance_monthly) * 12).toLocaleString("en-IN", { minimumFractionDigits: 2 })}</td>
                </tr>
                <tr>
                  <td>Special Allowance</td>
                  <td className="text-end">₹{Number(offer.compensation.special_allowance_monthly).toLocaleString("en-IN", { minimumFractionDigits: 2 })}</td>
                  <td className="text-end">₹{(Number(offer.compensation.special_allowance_monthly) * 12).toLocaleString("en-IN", { minimumFractionDigits: 2 })}</td>
                </tr>
                {Number(offer.compensation.other_allowances_monthly) > 0 && (
                  <tr>
                    <td>Other Allowances</td>
                    <td className="text-end">₹{Number(offer.compensation.other_allowances_monthly).toLocaleString("en-IN", { minimumFractionDigits: 2 })}</td>
                    <td className="text-end">₹{(Number(offer.compensation.other_allowances_monthly) * 12).toLocaleString("en-IN", { minimumFractionDigits: 2 })}</td>
                  </tr>
                )}
                <tr className="table-light fw-semibold">
                  <td>Monthly Gross Fixed Pay</td>
                  <td className="text-end">₹{Number(offer.compensation.monthly_gross_fixed).toLocaleString("en-IN", { minimumFractionDigits: 2 })}</td>
                  <td className="text-end">₹{(Number(offer.compensation.monthly_gross_fixed) * 12).toLocaleString("en-IN", { minimumFractionDigits: 2 })}</td>
                </tr>
                {Number(offer.compensation.variable_pay_annual) > 0 && (
                  <tr>
                    <td>Annual Performance / Variable Bonus</td>
                    <td className="text-end">—</td>
                    <td className="text-end">₹{Number(offer.compensation.variable_pay_annual).toLocaleString("en-IN", { minimumFractionDigits: 2 })}</td>
                  </tr>
                )}
                {Number(offer.compensation.joining_bonus) > 0 && (
                  <tr>
                    <td>One-Time Joining Bonus</td>
                    <td className="text-end">—</td>
                    <td className="text-end">₹{Number(offer.compensation.joining_bonus).toLocaleString("en-IN", { minimumFractionDigits: 2 })}</td>
                  </tr>
                )}
                <tr className="fw-bold" style={{ backgroundColor: "#eff6ff" }}>
                  <td>Total Cost to Company (Annual CTC)</td>
                  <td className="text-end">—</td>
                  <td className="text-end">₹{Number(offer.compensation.ctc_annual).toLocaleString("en-IN", { minimumFractionDigits: 2 })}</td>
                </tr>
              </tbody>
            </table>

            {offer.compensation?.compensation_notes && (
              <p className="small text-muted mb-3">
                <strong>Compensation Notes:</strong> {offer.compensation.compensation_notes}
              </p>
            )}

            {offer.terms_and_conditions && (
              <div className="mb-4 small">
                <strong>Terms &amp; Conditions:</strong>
                <div className="text-muted mt-1" style={{ whiteSpace: "pre-line" }}>{offer.terms_and_conditions}</div>
              </div>
            )}

            {/* Candidate Response Section */}
            <div className="border-top pt-4 mt-4 r2s-no-print">
              {offer.status === "Released" && !offer.is_expired ? (
                <div className="p-3 rounded border bg-light">
                  <h6 className="fw-bold mb-2 d-flex align-items-center gap-2">
                    <FileCheck size={17} className="text-primary" /> Candidate Offer Acceptance
                  </h6>
                  <div className="row g-2">
                    <div className="col-md-6">
                      <label className="form-label small fw-medium mb-1">Full Name (Digital Signature) *</label>
                      <input
                        className="form-control form-control-sm"
                        value={signatureName}
                        onChange={(e) => setSignatureName(e.target.value)}
                        placeholder="Type your full name to accept"
                      />
                    </div>
                    <div className="col-md-6">
                      <label className="form-label small fw-medium mb-1">Comments / Joining Notes (Optional)</label>
                      <input
                        className="form-control form-control-sm"
                        value={remarks}
                        onChange={(e) => setRemarks(e.target.value)}
                        placeholder="Confirm joining availability or remarks"
                      />
                    </div>
                  </div>
                  <div className="d-flex flex-wrap gap-2 mt-3">
                    <button
                      type="button"
                      disabled={submitting}
                      className="btn btn-success btn-sm d-inline-flex align-items-center gap-1"
                      onClick={() => submitDecision("Accepted")}
                    >
                      <CheckCircle2 size={15} /> {submitting ? "Submitting..." : "Accept Offer"}
                    </button>
                    <button
                      type="button"
                      disabled={submitting}
                      className="btn btn-outline-danger btn-sm d-inline-flex align-items-center gap-1"
                      onClick={() => submitDecision("Declined")}
                    >
                      <XCircle size={15} /> Decline Offer
                    </button>
                  </div>
                </div>
              ) : (
                <div className={`alert ${offer.status === "Accepted" ? "alert-success" : "alert-warning"} mb-0 small`}>
                  {offer.status === "Accepted" ? (
                    <>
                      <strong>Offer Accepted</strong> by <strong>{offer.accepted_signature_name}</strong> on{" "}
                      {offer.responded_at ? new Date(offer.responded_at).toLocaleString() : "record"}. HR has been notified and will initiate onboarding.
                    </>
                  ) : offer.is_expired ? (
                    <>This offer expired on {offer.role?.offer_valid_until}. Please contact HR for a revised offer letter.</>
                  ) : (
                    <>This offer is currently marked as <strong>{offer.status}</strong>.</>
                  )}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
