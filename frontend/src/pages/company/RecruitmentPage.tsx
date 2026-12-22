import React, { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  ArrowLeft,
  Calendar,
  CheckCircle2,
  Clock,
  Copy,
  ExternalLink,
  FileCheck,
  IndianRupee,
  Plus,
  Trash2,
  UserCheck,
  Wand2,
  X,
} from "lucide-react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";
import { PhoneInput } from "../../components/PhoneInput";
import { computeMonthlyGross, splitAnnualCtcMonthly } from "../../utils/compensation";

const STAGES = [
  "Applied",
  "Screening",
  "Interview",
  "Offered",
  "Offer Accepted",
  "Offer Rejected",
  "Offer On Hold",
  "Offer Withdrawn",
  "Hired",
  "Joined",
  "No Show",
  "Rejected",
];
const GENDERS = ["Male", "Female", "Other", "Prefer not to say"];

const addDaysIso = (days: number) => {
  const d = new Date();
  d.setDate(d.getDate() + days);
  return d.toISOString().slice(0, 10);
};

const formatStageDelta = (prevIso?: string, currIso?: string): string => {
  if (!prevIso || !currIso) return "";
  const diffMs = new Date(currIso).getTime() - new Date(prevIso).getTime();
  if (!Number.isFinite(diffMs) || diffMs < 0) return "";
  const totalMin = Math.floor(diffMs / 60000);
  if (totalMin < 1) return "< 1m";
  if (totalMin < 60) return `${totalMin}m`;
  const hrs = Math.floor(totalMin / 60);
  const mins = totalMin % 60;
  if (hrs < 24) return mins ? `${hrs}h ${mins}m` : `${hrs}h`;
  const days = Math.floor(hrs / 24);
  const remHrs = hrs % 24;
  return remHrs ? `${days}d ${remHrs}h` : `${days}d`;
};

export const RecruitmentPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const initialJobFilter = searchParams.get("job") || "";

  const [jobs, setJobs] = useState<any[]>([]);
  const [candidates, setCandidates] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [departments, setDepartments] = useState<any[]>([]);
  const [designations, setDesignations] = useState<any[]>([]);
  const [roleTemplates, setRoleTemplates] = useState<any[]>([]);
  const [jobFilter, setJobFilter] = useState(initialJobFilter);
  const [stageFilter, setStageFilter] = useState("");
  const [candForm, setCandForm] = useState({
    job_posting: initialJobFilter,
    full_name: "",
    email: "",
    phone: "",
    gender: "",
    experience_years: "",
  });
  const [resumeFile, setResumeFile] = useState<File | null>(null);

  // Interview state
  const [interviewCand, setInterviewCand] = useState<any | null>(null);
  const [interviewForm, setInterviewForm] = useState({
    interview_date: "",
    interview_mode: "Video",
    interview_panel_ids: [] as number[],
    interview_panel_extra: "",
  });
  const [panelPickerId, setPanelPickerId] = useState("");

  // Role-Wise Compensation Template Drawer
  const [showRoleBands, setShowRoleBands] = useState(false);
  const EMPTY_BAND = {
    designation: "",
    ctc_annual: "1200000.00",
    basic_monthly: "50000.00",
    hra_monthly: "20000.00",
    conveyance_monthly: "1600.00",
    special_allowance_monthly: "28400.00",
    other_allowances_monthly: "0.00",
    variable_pay_annual: "0.00",
    joining_bonus: "0.00",
    tax_regime: "New",
    work_state: "Maharashtra",
    pf_applicable: true,
    esi_applicable: false,
    pt_applicable: true,
    lwf_applicable: true,
    notes: "",
  };
  const [bandForm, setBandForm] = useState({ ...EMPTY_BAND });
  const [editingBandId, setEditingBandId] = useState<number | null>(null);

  // Offer Rollout Panel State
  const [offerCand, setOfferCand] = useState<any | null>(null);
  const [expandedTimelineId, setExpandedTimelineId] = useState<number | null>(null);
  const [offerForm, setOfferForm] = useState({
    role_template: "",
    offered_designation: "",
    department: "",
    offered_role_title: "",
    work_location: "",
    employment_type: "Full-Time",
    proposed_joining_date: addDaysIso(21),
    offer_valid_until: addDaysIso(7),
    probation_months: "6",
    notice_period_days: "30",
    ctc_annual: "1200000.00",
    basic_monthly: "50000.00",
    hra_monthly: "20000.00",
    conveyance_monthly: "1600.00",
    special_allowance_monthly: "28400.00",
    other_allowances_monthly: "0.00",
    variable_pay_annual: "0.00",
    joining_bonus: "0.00",
    tax_regime: "New",
    work_state: "Maharashtra",
    pf_applicable: true,
    esi_applicable: false,
    pt_applicable: true,
    lwf_applicable: true,
    compensation_notes: "",
    terms_and_conditions:
      "1. Employment is contingent upon background and document verification.\n2. Standard company policies, confidentiality, and IT security agreements apply.",
  });
  const [lastAcceptanceUrl, setLastAcceptanceUrl] = useState("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = () => {
    api.get("/company/ops/jobs/").then((res) => {
      const list = res.data.results || [];
      setJobs(list);
      setCandForm((f) => {
        if (f.job_posting || list.length === 0) return f;
        return { ...f, job_posting: String(list[0].id) };
      });
    });
    api.get("/company/ops/candidates/").then((res) => setCandidates(res.data.results || []));
    api.get("/company/hr/employees/").then((res) => {
      const list = (res.data.results || []).filter(
        (e: any) => !["Terminated", "Inactive"].includes(e.employment_status)
      );
      setEmployees(list);
    });
    api.get("/company/hr/departments/").then((res) => setDepartments(res.data.results || []));
    api.get("/company/hr/designations/").then((res) => {
      const list = res.data.results || [];
      setDesignations(list);
      setBandForm((b) => (b.designation || list.length === 0 ? b : { ...b, designation: String(list[0].id) }));
    });
    api.get("/company/ops/role-compensations/").then((res) => setRoleTemplates(res.data.results || []));
  };

  useEffect(() => {
    load();
  }, []);

  const addCandidate = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      const fd = new FormData();
      fd.append("job_posting", String(Number(candForm.job_posting)));
      fd.append("full_name", candForm.full_name.trim());
      fd.append("email", candForm.email.trim());
      fd.append("phone", candForm.phone.trim());
      if (candForm.gender) fd.append("gender", candForm.gender);
      fd.append("experience_years", candForm.experience_years.trim() || "0.0");
      if (resumeFile) fd.append("resume", resumeFile);

      await api.post("/company/ops/candidates/", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setCandForm((prev) => ({
        ...prev,
        full_name: "",
        email: "",
        phone: "",
        gender: "",
        experience_years: "",
      }));
      setResumeFile(null);
      setMsg("Candidate added to applicant pipeline.");
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to add candidate.");
    }
  };

  const moveStage = async (id: number, stage: string) => {
    await api.post(`/company/ops/candidates/${id}/move-stage/`, { stage });
    load();
  };

  const addPanelist = (empIdStr: string) => {
    setPanelPickerId("");
    const eid = Number(empIdStr);
    if (!eid) return;
    setInterviewForm((prev) =>
      prev.interview_panel_ids.includes(eid)
        ? prev
        : { ...prev, interview_panel_ids: [...prev.interview_panel_ids, eid] }
    );
  };

  const removePanelist = (eid: number) => {
    setInterviewForm((prev) => ({
      ...prev,
      interview_panel_ids: prev.interview_panel_ids.filter((id) => id !== eid),
    }));
  };

  const scheduleInterview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!interviewCand) return;
    setMsg("");
    setErr("");
    try {
      await api.post(`/company/ops/candidates/${interviewCand.id}/schedule-interview/`, {
        interview_date: interviewForm.interview_date,
        interview_mode: interviewForm.interview_mode,
        interview_panel_ids: interviewForm.interview_panel_ids,
        interview_panel: interviewForm.interview_panel_extra,
      });
      setMsg(`Interview scheduled for ${interviewCand.full_name}.`);
      setInterviewCand(null);
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to schedule interview.");
    }
  };

  const applyRoleTemplateToOffer = (tpl: any, base?: any) => {
    const src = base || offerForm;
    setOfferForm({
      ...src,
      role_template: String(tpl.id),
      offered_designation: String(tpl.designation),
      ctc_annual: String(tpl.ctc_annual),
      basic_monthly: String(tpl.basic_monthly),
      hra_monthly: String(tpl.hra_monthly),
      conveyance_monthly: String(tpl.conveyance_monthly || "0.00"),
      special_allowance_monthly: String(tpl.special_allowance_monthly),
      other_allowances_monthly: String(tpl.other_allowances_monthly || "0.00"),
      variable_pay_annual: String(tpl.variable_pay_annual || "0.00"),
      joining_bonus: String(tpl.joining_bonus || "0.00"),
      tax_regime: tpl.tax_regime || "New",
      work_state: tpl.work_state || "Maharashtra",
      pf_applicable: Boolean(tpl.pf_applicable),
      esi_applicable: Boolean(tpl.esi_applicable),
      pt_applicable: Boolean(tpl.pt_applicable),
      lwf_applicable: Boolean(tpl.lwf_applicable),
    });
  };

  const openOfferRollout = (cand: any) => {
    setMsg("");
    setErr("");
    setInterviewCand(null);
    const existingOffer = cand.latest_offer;
    const desigId = cand.job_designation ? String(cand.job_designation) : "";
    const matchingTpl = roleTemplates.find((t) => String(t.designation) === desigId);

    const baseState = {
      ...offerForm,
      role_template: existingOffer?.role_template
        ? String(existingOffer.role_template)
        : matchingTpl
          ? String(matchingTpl.id)
          : "",
      offered_designation: existingOffer?.offered_designation
        ? String(existingOffer.offered_designation)
        : desigId,
      department: existingOffer?.department
        ? String(existingOffer.department)
        : cand.job_department
          ? String(cand.job_department)
          : "",
      offered_role_title: existingOffer?.offered_role_title || cand.job_title || "",
      work_location: existingOffer?.work_location || cand.job_location || "",
      employment_type: existingOffer?.employment_type || cand.job_employment_type || "Full-Time",
      proposed_joining_date: existingOffer?.proposed_joining_date || addDaysIso(21),
      offer_valid_until: existingOffer?.offer_valid_until || addDaysIso(7),
      probation_months: String(existingOffer?.probation_months ?? 6),
      notice_period_days: String(existingOffer?.notice_period_days ?? 30),
      compensation_notes: existingOffer?.compensation_notes || "",
    };

    if (existingOffer) {
      setOfferForm({
        ...baseState,
        ctc_annual: String(existingOffer.ctc_annual),
        basic_monthly: String(existingOffer.basic_monthly),
        hra_monthly: String(existingOffer.hra_monthly),
        conveyance_monthly: String(existingOffer.conveyance_monthly || "0.00"),
        special_allowance_monthly: String(existingOffer.special_allowance_monthly),
        other_allowances_monthly: String(existingOffer.other_allowances_monthly || "0.00"),
        variable_pay_annual: String(existingOffer.variable_pay_annual || "0.00"),
        joining_bonus: String(existingOffer.joining_bonus || "0.00"),
        tax_regime: existingOffer.tax_regime || "New",
        work_state: existingOffer.work_state || "Maharashtra",
        pf_applicable: Boolean(existingOffer.pf_applicable),
        esi_applicable: Boolean(existingOffer.esi_applicable),
        pt_applicable: Boolean(existingOffer.pt_applicable),
        lwf_applicable: Boolean(existingOffer.lwf_applicable),
      });
    } else if (matchingTpl) {
      applyRoleTemplateToOffer(matchingTpl, baseState);
    } else {
      setOfferForm(baseState);
    }
    setOfferCand(cand);
  };

  const releaseOffer = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!offerCand) return;
    setMsg("");
    setErr("");
    setLastAcceptanceUrl("");
    try {
      const payload: any = {
        ...offerForm,
        role_template: offerForm.role_template ? Number(offerForm.role_template) : null,
        offered_designation: offerForm.offered_designation ? Number(offerForm.offered_designation) : null,
        department: offerForm.department ? Number(offerForm.department) : null,
        probation_months: Number(offerForm.probation_months) || 6,
        notice_period_days: Number(offerForm.notice_period_days) || 30,
      };
      const res = await api.post(`/company/ops/candidates/${offerCand.id}/release-offer/`, payload);
      setLastAcceptanceUrl(res.data.acceptance_url || "");
      setMsg(
        `Offer ${res.data.offer?.offer_number || ""} released to ${offerCand.full_name} (${offerCand.email}). Acceptance link has been emailed.`
      );
      setOfferCand(null);
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to release offer letter.");
    }
  };

  const saveRoleBand = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      const payload = { ...bandForm, designation: Number(bandForm.designation) };
      if (editingBandId) {
        await api.patch(`/company/ops/role-compensations/${editingBandId}/`, payload);
        setMsg("Role salary template updated.");
      } else {
        await api.post("/company/ops/role-compensations/", payload);
        setMsg("Role salary template created.");
      }
      setEditingBandId(null);
      setBandForm({ ...EMPTY_BAND, designation: designations[0]?.id ? String(designations[0].id) : "" });
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to save role salary template.");
    }
  };

  const deleteRoleBand = async (t: any) => {
    if (!window.confirm(`Delete compensation band for ${t.designation_title}?`)) return;
    setMsg("");
    setErr("");
    try {
      await api.delete(`/company/ops/role-compensations/${t.id}/`);
      setMsg("Role salary template deleted.");
      load();
    } catch {
      setErr("Failed to delete role template.");
    }
  };

  const convertToEmployee = async (cand: any) => {
    setMsg("");
    setErr("");
    try {
      const res = await api.post(`/company/ops/candidates/${cand.id}/convert-to-employee/`, {});
      const compNote = res.data.compensation_applied ? " with offered salary structure applied to Payroll" : "";
      setMsg(`Processed hire ${cand.full_name} -> Onboarding Employee (${res.data.employee_code})${compNote}.`);
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to convert candidate to employee.");
    }
  };

  const copyLink = async (url: string) => {
    try {
      await navigator.clipboard.writeText(url);
      setMsg("Candidate offer acceptance link copied to clipboard.");
    } catch {
      setMsg(`Offer Acceptance Link: ${url}`);
    }
  };

  const filteredCandidates = useMemo(() => {
    return candidates.filter((c) => {
      if (jobFilter && String(c.job_posting) !== jobFilter) return false;
      if (stageFilter && c.stage !== stageFilter) return false;
      return true;
    });
  }, [candidates, jobFilter, stageFilter]);

  const offerMonthlyGross = computeMonthlyGross(offerForm);

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">Applicant Tracking &amp; Interviews</h4>
          <p className="text-muted small mb-0">
            Manage candidates, interviews, role-based offer rollouts with editable compensation, and HR onboarding
          </p>
        </div>
        <div className="d-flex flex-wrap gap-2">
          <button
            type="button"
            className={`btn btn-sm ${showRoleBands ? "btn-primary" : "btn-outline-primary"} d-inline-flex align-items-center gap-1`}
            onClick={() => setShowRoleBands((s) => !s)}
          >
            <IndianRupee size={14} /> Role Salary Bands ({roleTemplates.length})
          </button>
          <Link to="/company/recruitment/jobs" className="btn btn-sm btn-outline-secondary d-inline-flex align-items-center gap-1">
            <ArrowLeft size={14} /> Manage Job Openings
          </Link>
        </div>
      </div>

      {msg && (
        <div className="alert alert-success py-2 small d-flex flex-wrap justify-content-between align-items-center gap-2">
          <span>{msg}</span>
          {lastAcceptanceUrl && (
            <div className="d-flex gap-2">
              <button type="button" className="btn btn-xs btn-outline-success btn-sm py-0 px-2" onClick={() => copyLink(lastAcceptanceUrl)}>
                <Copy size={12} className="me-1" /> Copy Acceptance Link
              </button>
              <a href={lastAcceptanceUrl} target="_blank" rel="noreferrer" className="btn btn-sm btn-success py-0 px-2">
                <ExternalLink size={12} className="me-1" /> Preview Candidate Link
              </a>
            </div>
          )}
        </div>
      )}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      {/* Role-Wise Compensation Bands Manager (Quick Inline Access for Offer Rollouts) */}
      {showRoleBands && (
        <div className="r2s-card p-4 mb-4 border border-primary-subtle">
          <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
            <div>
              <h6 className="fw-bold mb-0">Role-Wise Salary Compensation Templates</h6>
              <div className="text-muted small">
                Define default compensation per role/designation; values pull automatically into offer rollouts and remain editable per candidate.
              </div>
            </div>
            <button
              type="button"
              className="btn btn-sm btn-outline-secondary d-inline-flex align-items-center gap-1"
              onClick={() => setBandForm({ ...bandForm, ...splitAnnualCtcMonthly(bandForm.ctc_annual) })}
            >
              <Wand2 size={14} /> Auto-Split CTC
            </button>
          </div>

          <form onSubmit={saveRoleBand} className="row g-2 align-items-end mb-3">
            <div className="col-md-3">
              <label className="form-label small mb-1">Role / Designation *</label>
              <select
                className="form-select form-select-sm"
                required
                disabled={editingBandId !== null}
                value={bandForm.designation}
                onChange={(e) => setBandForm({ ...bandForm, designation: e.target.value })}
              >
                <option value="">-- Select Designation --</option>
                {designations.map((d) => (
                  <option key={d.id} value={d.id}>{d.code} · {d.title}</option>
                ))}
              </select>
            </div>
            <div className="col-md-2">
              <label className="form-label small mb-1">Annual CTC (₹) *</label>
              <input type="number" step="0.01" required className="form-control form-control-sm" value={bandForm.ctc_annual} onChange={(e) => setBandForm({ ...bandForm, ctc_annual: e.target.value })} />
            </div>
            <div className="col-md-2">
              <label className="form-label small mb-1">Basic / mo *</label>
              <input type="number" step="0.01" required className="form-control form-control-sm" value={bandForm.basic_monthly} onChange={(e) => setBandForm({ ...bandForm, basic_monthly: e.target.value })} />
            </div>
            <div className="col-md-1">
              <label className="form-label small mb-1">HRA</label>
              <input type="number" step="0.01" className="form-control form-control-sm" value={bandForm.hra_monthly} onChange={(e) => setBandForm({ ...bandForm, hra_monthly: e.target.value })} />
            </div>
            <div className="col-md-2">
              <label className="form-label small mb-1">Special Allow</label>
              <input type="number" step="0.01" className="form-control form-control-sm" value={bandForm.special_allowance_monthly} onChange={(e) => setBandForm({ ...bandForm, special_allowance_monthly: e.target.value })} />
            </div>
            <div className="col-md-2 d-flex gap-1">
              <button type="submit" disabled={!designations.length} className="btn btn-sm btn-primary flex-grow-1">
                <Plus size={14} className="me-1" /> {editingBandId ? "Update" : "Save Band"}
              </button>
              {editingBandId && (
                <button type="button" className="btn btn-sm btn-outline-secondary" onClick={() => { setEditingBandId(null); setBandForm({ ...EMPTY_BAND }); }}>
                  Cancel
                </button>
              )}
            </div>
          </form>

          {roleTemplates.length > 0 && (
            <div className="table-responsive">
              <table className="table table-sm align-middle mb-0">
                <thead className="table-light">
                  <tr><th>Role</th><th>Annual CTC</th><th>Monthly Gross</th><th>Basic / HRA / Special</th><th className="text-end">Actions</th></tr>
                </thead>
                <tbody>
                  {roleTemplates.map((t) => (
                    <tr key={t.id}>
                      <td className="small fw-semibold">{t.designation_title} ({t.designation_code})</td>
                      <td className="small">₹{t.ctc_annual}</td>
                      <td className="small fw-semibold">₹{t.monthly_gross_fixed}</td>
                      <td className="small text-muted">₹{t.basic_monthly} / ₹{t.hra_monthly} / ₹{t.special_allowance_monthly}</td>
                      <td className="text-end">
                        <button type="button" className="btn btn-sm btn-link text-danger p-0" onClick={() => deleteRoleBand(t)} title="Delete Band">
                          <Trash2 size={14} />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Add Candidate */}
      <div className="r2s-card p-4 mb-4">
        <h6 className="fw-bold mb-3">Add Candidate to Pipeline</h6>
        {jobs.length === 0 ? (
          <div className="small text-muted">
            No job openings found. <Link to="/company/recruitment/jobs">Create a Job Opening first</Link> to add candidates.
          </div>
        ) : (
          <form onSubmit={addCandidate} className="row g-3 align-items-end">
            <div className="col-md-4">
              <label className="form-label small fw-medium mb-1">Job Opening *</label>
              <select
                className="form-select form-select-sm"
                required
                value={candForm.job_posting}
                onChange={(e) => setCandForm({ ...candForm, job_posting: e.target.value })}
              >
                {jobs.map((j) => (
                  <option key={j.id} value={j.id}>{j.code} · {j.title}</option>
                ))}
              </select>
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-medium mb-1">Candidate Full Name *</label>
              <input className="form-control form-control-sm" placeholder="e.g., Ananya Iyer" required value={candForm.full_name} onChange={(e) => setCandForm({ ...candForm, full_name: e.target.value })} />
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-medium mb-1">Email Address *</label>
              <input type="email" className="form-control form-control-sm" placeholder="candidate@email.com" required value={candForm.email} onChange={(e) => setCandForm({ ...candForm, email: e.target.value })} />
            </div>

            <div className="col-md-4">
              <label className="form-label small fw-medium mb-1">Phone Number</label>
              <PhoneInput size="sm" value={candForm.phone} onChange={(val) => setCandForm({ ...candForm, phone: val })} />
            </div>
            <div className="col-md-2">
              <label className="form-label small fw-medium mb-1">Gender</label>
              <select className="form-select form-select-sm" value={candForm.gender} onChange={(e) => setCandForm({ ...candForm, gender: e.target.value })}>
                <option value="">-- Select Gender --</option>
                {GENDERS.map((g) => <option key={g} value={g}>{g}</option>)}
              </select>
            </div>
            <div className="col-md-2">
              <label className="form-label small fw-medium mb-1">Experience (Years)</label>
              <input type="number" step="0.5" min="0" className="form-control form-control-sm" placeholder="e.g., 3.5" value={candForm.experience_years} onChange={(e) => setCandForm({ ...candForm, experience_years: e.target.value })} />
            </div>
            <div className="col-md-3">
              <label className="form-label small fw-medium mb-1">Resume (PDF / DOC)</label>
              <input type="file" accept=".pdf,.doc,.docx" className="form-control form-control-sm" onChange={(e) => setResumeFile(e.target.files?.[0] || null)} />
            </div>
            <div className="col-md-1">
              <button type="submit" className="btn btn-sm btn-primary w-100">Add</button>
            </div>
          </form>
        )}
      </div>

      {/* Offer Letter Release & Editable Compensation Panel */}
      {offerCand && (
        <form onSubmit={releaseOffer} className="r2s-card p-4 mb-4 border border-success-subtle">
          <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3 pb-2 border-bottom">
            <div>
              <h6 className="fw-bold mb-0 d-flex align-items-center gap-2">
                <FileCheck size={18} className="text-success" />
                Release Employment Offer — {offerCand.full_name}
              </h6>
              <div className="text-muted small">
                Applied Role: <strong>{offerCand.job_code} · {offerCand.job_title}</strong> ({offerCand.email}) · Modify any compensation value below before sending acceptance link.
              </div>
            </div>
            <div className="d-flex gap-2">
              <button
                type="button"
                className="btn btn-sm btn-outline-secondary d-inline-flex align-items-center gap-1"
                onClick={() => setOfferForm({ ...offerForm, ...splitAnnualCtcMonthly(offerForm.ctc_annual) })}
              >
                <Wand2 size={14} /> Re-Split CTC
              </button>
              <button type="button" className="btn btn-sm btn-outline-secondary" onClick={() => setOfferCand(null)}>Close</button>
            </div>
          </div>

          <div className="row g-3 mb-3">
            <div className="col-md-4">
              <label className="form-label small fw-medium mb-1">Pull Compensation from Role Template</label>
              <select
                className="form-select form-select-sm"
                value={offerForm.role_template}
                onChange={(e) => {
                  const tpl = roleTemplates.find((t) => String(t.id) === e.target.value);
                  if (tpl) applyRoleTemplateToOffer(tpl);
                  else setOfferForm({ ...offerForm, role_template: "" });
                }}
              >
                <option value="">-- Custom / Manual Compensation --</option>
                {roleTemplates.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.designation_title} ({t.designation_code}) — CTC ₹{t.ctc_annual}
                  </option>
                ))}
              </select>
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-medium mb-1">Offered Role Title *</label>
              <input className="form-control form-control-sm" required value={offerForm.offered_role_title} onChange={(e) => setOfferForm({ ...offerForm, offered_role_title: e.target.value })} />
            </div>
            <div className="col-md-2">
              <label className="form-label small fw-medium mb-1">Designation</label>
              <select
                className="form-select form-select-sm"
                value={offerForm.offered_designation}
                onChange={(e) => {
                  const desigId = e.target.value;
                  const tpl = roleTemplates.find((t) => String(t.designation) === desigId);
                  if (tpl) {
                    applyRoleTemplateToOffer(tpl, { ...offerForm, offered_designation: desigId });
                  } else {
                    setOfferForm({ ...offerForm, offered_designation: desigId });
                  }
                }}
              >
                <option value="">-- Select --</option>
                {designations.map((d) => <option key={d.id} value={d.id}>{d.title}</option>)}
              </select>
            </div>
            <div className="col-md-2">
              <label className="form-label small fw-medium mb-1">Department</label>
              <select className="form-select form-select-sm" value={offerForm.department} onChange={(e) => setOfferForm({ ...offerForm, department: e.target.value })}>
                <option value="">-- Select --</option>
                {departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
              </select>
            </div>

            <div className="col-md-3">
              <label className="form-label small fw-medium mb-1">Work Location</label>
              <input className="form-control form-control-sm" value={offerForm.work_location} onChange={(e) => setOfferForm({ ...offerForm, work_location: e.target.value })} />
            </div>
            <div className="col-md-2">
              <label className="form-label small fw-medium mb-1">Employment Type</label>
              <select className="form-select form-select-sm" value={offerForm.employment_type} onChange={(e) => setOfferForm({ ...offerForm, employment_type: e.target.value })}>
                <option value="Full-Time">Full-Time</option>
                <option value="Part-Time">Part-Time</option>
                <option value="Contract">Contract</option>
                <option value="Intern">Intern</option>
              </select>
            </div>
            <div className="col-md-2">
              <label className="form-label small fw-medium mb-1">Joining Date *</label>
              <input type="date" required className="form-control form-control-sm" value={offerForm.proposed_joining_date} onChange={(e) => setOfferForm({ ...offerForm, proposed_joining_date: e.target.value })} />
            </div>
            <div className="col-md-2">
              <label className="form-label small fw-medium mb-1">Offer Valid Until *</label>
              <input type="date" required className="form-control form-control-sm" value={offerForm.offer_valid_until} onChange={(e) => setOfferForm({ ...offerForm, offer_valid_until: e.target.value })} />
            </div>
            <div className="col-md-1">
              <label className="form-label small fw-medium mb-1">Prob (mo)</label>
              <input type="number" min="0" className="form-control form-control-sm" value={offerForm.probation_months} onChange={(e) => setOfferForm({ ...offerForm, probation_months: e.target.value })} />
            </div>
            <div className="col-md-2">
              <label className="form-label small fw-medium mb-1">Notice (days)</label>
              <input type="number" min="0" className="form-control form-control-sm" value={offerForm.notice_period_days} onChange={(e) => setOfferForm({ ...offerForm, notice_period_days: e.target.value })} />
            </div>
          </div>

          <div className="p-3 rounded border mb-3">
            <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
              <span className="small fw-bold">Editable Compensation Package (Candidate Override Supported)</span>
              <span className="badge text-bg-primary">
                Monthly Gross Fixed: ₹{offerMonthlyGross.toLocaleString("en-IN", { minimumFractionDigits: 2 })}
              </span>
            </div>
            <div className="row g-2">
              <div className="col-md-2">
                <label className="form-label small mb-1">Annual CTC (₹) *</label>
                <input type="number" step="0.01" required className="form-control form-control-sm" value={offerForm.ctc_annual} onChange={(e) => setOfferForm({ ...offerForm, ctc_annual: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small mb-1">Basic / mo *</label>
                <input type="number" step="0.01" required className="form-control form-control-sm" value={offerForm.basic_monthly} onChange={(e) => setOfferForm({ ...offerForm, basic_monthly: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small mb-1">HRA / mo</label>
                <input type="number" step="0.01" className="form-control form-control-sm" value={offerForm.hra_monthly} onChange={(e) => setOfferForm({ ...offerForm, hra_monthly: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small mb-1">Conveyance / mo</label>
                <input type="number" step="0.01" className="form-control form-control-sm" value={offerForm.conveyance_monthly} onChange={(e) => setOfferForm({ ...offerForm, conveyance_monthly: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small mb-1">Special Allow / mo</label>
                <input type="number" step="0.01" className="form-control form-control-sm" value={offerForm.special_allowance_monthly} onChange={(e) => setOfferForm({ ...offerForm, special_allowance_monthly: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small mb-1">Other Allow / mo</label>
                <input type="number" step="0.01" className="form-control form-control-sm" value={offerForm.other_allowances_monthly} onChange={(e) => setOfferForm({ ...offerForm, other_allowances_monthly: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small mb-1">Variable Pay / yr</label>
                <input type="number" step="0.01" className="form-control form-control-sm" value={offerForm.variable_pay_annual} onChange={(e) => setOfferForm({ ...offerForm, variable_pay_annual: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small mb-1">Joining Bonus</label>
                <input type="number" step="0.01" className="form-control form-control-sm" value={offerForm.joining_bonus} onChange={(e) => setOfferForm({ ...offerForm, joining_bonus: e.target.value })} />
              </div>
              <div className="col-md-2">
                <label className="form-label small mb-1">Work State</label>
                <select className="form-select form-select-sm" value={offerForm.work_state} onChange={(e) => setOfferForm({ ...offerForm, work_state: e.target.value })}>
                  <option value="Maharashtra">Maharashtra</option>
                  <option value="Karnataka">Karnataka</option>
                  <option value="Tamil Nadu">Tamil Nadu</option>
                  <option value="Delhi">Delhi</option>
                </select>
              </div>
              <div className="col-md-2">
                <label className="form-label small mb-1">Tax Regime</label>
                <select className="form-select form-select-sm" value={offerForm.tax_regime} onChange={(e) => setOfferForm({ ...offerForm, tax_regime: e.target.value })}>
                  <option value="New">New Regime</option>
                  <option value="Old">Old Regime</option>
                </select>
              </div>
              <div className="col-md-4 d-flex align-items-end gap-3 pb-1">
                <label className="small"><input type="checkbox" className="form-check-input me-1" checked={offerForm.pf_applicable} onChange={(e) => setOfferForm({ ...offerForm, pf_applicable: e.target.checked })} />PF</label>
                <label className="small"><input type="checkbox" className="form-check-input me-1" checked={offerForm.esi_applicable} onChange={(e) => setOfferForm({ ...offerForm, esi_applicable: e.target.checked })} />ESI</label>
                <label className="small"><input type="checkbox" className="form-check-input me-1" checked={offerForm.pt_applicable} onChange={(e) => setOfferForm({ ...offerForm, pt_applicable: e.target.checked })} />PT</label>
                <label className="small"><input type="checkbox" className="form-check-input me-1" checked={offerForm.lwf_applicable} onChange={(e) => setOfferForm({ ...offerForm, lwf_applicable: e.target.checked })} />LWF</label>
              </div>
              <div className="col-md-6">
                <label className="form-label small mb-1">Compensation / Revision Notes</label>
                <input className="form-control form-control-sm" placeholder="e.g., Adjusted above role band for niche architecture skills" value={offerForm.compensation_notes} onChange={(e) => setOfferForm({ ...offerForm, compensation_notes: e.target.value })} />
              </div>
              <div className="col-md-6">
                <label className="form-label small mb-1">Offer Terms &amp; Conditions</label>
                <input className="form-control form-control-sm" value={offerForm.terms_and_conditions} onChange={(e) => setOfferForm({ ...offerForm, terms_and_conditions: e.target.value })} />
              </div>
            </div>
          </div>

          <div className="d-flex justify-content-end gap-2">
            <button type="button" className="btn btn-sm btn-outline-secondary" onClick={() => setOfferCand(null)}>Cancel</button>
            <button type="submit" className="btn btn-sm btn-success d-inline-flex align-items-center gap-1">
              <FileCheck size={15} /> Release Offer &amp; Email Acceptance Link
            </button>
          </div>
        </form>
      )}

      {/* Schedule Interview */}
      {interviewCand && (
        <form onSubmit={scheduleInterview} className="r2s-card p-3 mb-4 border border-primary-subtle">
          <h6 className="fw-bold mb-2">Schedule Interview — {interviewCand.full_name}</h6>
          <div className="row g-2 align-items-end">
            <div className="col-md-3">
              <label className="form-label small mb-1">Date &amp; Time *</label>
              <input type="datetime-local" required className="form-control form-control-sm" value={interviewForm.interview_date} onChange={(e) => setInterviewForm({ ...interviewForm, interview_date: e.target.value })} />
            </div>
            <div className="col-md-2">
              <label className="form-label small mb-1">Mode</label>
              <select className="form-select form-select-sm" value={interviewForm.interview_mode} onChange={(e) => setInterviewForm({ ...interviewForm, interview_mode: e.target.value })}>
                <option value="Video">Video</option>
                <option value="In-Person">In-Person</option>
                <option value="Phone">Phone</option>
              </select>
            </div>
            <div className="col-md-4">
              <label className="form-label small mb-1">Interview Panel (from Employee Directory)</label>
              <select className="form-select form-select-sm" value={panelPickerId} onChange={(e) => addPanelist(e.target.value)}>
                <option value="">-- Select panelist(s) from company directory --</option>
                {employees
                  .filter((emp) => !interviewForm.interview_panel_ids.includes(emp.id))
                  .map((emp) => (
                    <option key={emp.id} value={emp.id}>
                      {emp.full_name} ({emp.employee_code}){emp.designation_title ? ` · ${emp.designation_title}` : ""}
                    </option>
                  ))}
              </select>
            </div>
            <div className="col-md-3 d-flex gap-2">
              <button type="submit" className="btn btn-sm btn-primary flex-grow-1">Save</button>
              <button type="button" className="btn btn-sm btn-outline-secondary" onClick={() => setInterviewCand(null)}>Cancel</button>
            </div>
          </div>

          {interviewForm.interview_panel_ids.length > 0 ? (
            <div className="d-flex flex-wrap gap-2 mt-2">
              {interviewForm.interview_panel_ids.map((eid) => {
                const emp = employees.find((e) => e.id === eid);
                if (!emp) return null;
                return (
                  <span key={eid} className="badge rounded-pill d-inline-flex align-items-center gap-1 px-2 py-1" style={{ backgroundColor: "rgba(37, 99, 235, 0.12)", color: "#1d4ed8", fontSize: "0.76rem" }}>
                    <span>{emp.full_name} ({emp.employee_code})</span>
                    <button type="button" className="btn btn-link p-0 border-0 text-danger lh-1" onClick={() => removePanelist(eid)} aria-label={`Remove ${emp.full_name}`}><X size={12} /></button>
                  </span>
                );
              })}
            </div>
          ) : (
            <div className="mt-2">
              <input className="form-control form-control-sm" placeholder="Or enter panelist names manually if external" value={interviewForm.interview_panel_extra} onChange={(e) => setInterviewForm({ ...interviewForm, interview_panel_extra: e.target.value })} />
            </div>
          )}
        </form>
      )}

      {/* Candidate Pipeline */}
      <div className="r2s-card p-4">
        <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
          <h6 className="fw-bold mb-0">Candidate Pipeline ({filteredCandidates.length})</h6>
          <div className="d-flex flex-wrap gap-2">
            <select className="form-select form-select-sm" style={{ width: 200 }} value={jobFilter} onChange={(e) => setJobFilter(e.target.value)}>
              <option value="">All Job Openings</option>
              {jobs.map((j) => <option key={j.id} value={j.id}>{j.code} · {j.title}</option>)}
            </select>
            <select className="form-select form-select-sm" style={{ width: 150 }} value={stageFilter} onChange={(e) => setStageFilter(e.target.value)}>
              <option value="">All Stages</option>
              {STAGES.map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
          </div>
        </div>

        <div className="table-responsive">
          <table className="table table-sm align-middle mb-0">
            <thead className="table-light">
              <tr>
                <th>Candidate</th>
                <th>Job / Offer / Interview</th>
                <th>Resume</th>
                <th>Stage</th>
                <th>Move Stage</th>
                <th className="text-end">Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredCandidates.map((c) => {
                const off = c.latest_offer;
                const offerAccepted = off?.status === "Accepted";
                const history = Array.isArray(c.stage_history) ? c.stage_history : [];
                const latestEvent = history.length ? history[history.length - 1] : null;
                const isExpanded = expandedTimelineId === c.id;
                return (
                  <React.Fragment key={c.id}>
                    <tr>
                      <td>
                        <div className="small fw-semibold">{c.full_name}</div>
                        <div className="text-muted" style={{ fontSize: "0.72rem" }}>
                          {c.email}
                          {c.phone ? ` · ${c.phone}` : ""}
                          {c.gender ? ` · ${c.gender}` : ""}
                          {` · ${c.experience_years} yrs exp`}
                        </div>
                      </td>
                      <td className="small">
                        <div className="fw-medium">{c.job_code} · {c.job_title}</div>
                        {c.interview_date && (
                          <div className="text-muted" style={{ fontSize: "0.72rem" }}>
                            {c.interview_mode}: {new Date(c.interview_date).toLocaleString()} {c.interview_panel ? `(${c.interview_panel})` : ""}
                          </div>
                        )}
                        {off && (
                          <div className="mt-1 d-flex flex-wrap align-items-center gap-1" style={{ fontSize: "0.74rem" }}>
                            <span className={`badge ${off.status === "Accepted" ? "bg-success" : off.status === "Declined" ? "bg-danger" : "bg-info text-dark"}`}>
                              {off.offer_number} · {off.status}
                            </span>
                            <span className="text-muted">
                              CTC ₹{off.ctc_annual} · DOJ {off.proposed_joining_date}
                            </span>
                            {off.acceptance_url && (
                              <button type="button" className="btn btn-link btn-sm p-0 text-decoration-none" title="Copy Offer Acceptance Link" onClick={() => copyLink(off.acceptance_url)}>
                                <Copy size={12} />
                              </button>
                            )}
                          </div>
                        )}
                      </td>
                      <td className="small">
                        {c.resume ? <a href={c.resume} target="_blank" rel="noreferrer" className="text-decoration-none">View</a> : "—"}
                      </td>
                      <td>
                        <StatusBadge status={c.stage} />
                        <div className="text-muted mt-1" style={{ fontSize: "0.7rem" }}>
                          {latestEvent?.changed_at
                            ? new Date(latestEvent.changed_at).toLocaleString()
                            : c.created_at
                              ? new Date(c.created_at).toLocaleString()
                              : ""}
                        </div>
                        <button
                          type="button"
                          className="btn btn-link btn-sm p-0 text-decoration-none d-inline-flex align-items-center gap-1"
                          style={{ fontSize: "0.72rem" }}
                          onClick={() => setExpandedTimelineId(isExpanded ? null : c.id)}
                        >
                          <Clock size={11} />
                          {isExpanded ? "Hide Timeline" : `Timeline (${history.length || 1})`}
                        </button>
                      </td>
                      <td>
                        <select className="form-select form-select-sm" style={{ width: 145 }} value={c.stage} onChange={(e) => moveStage(c.id, e.target.value)}>
                          {STAGES.map((s) => <option key={s} value={s}>{s}</option>)}
                        </select>
                      </td>
                      <td className="text-end">
                        <div className="btn-group btn-group-sm">
                          <button
                            type="button"
                            className={`btn ${isExpanded ? "btn-secondary" : "btn-outline-secondary"}`}
                            onClick={() => setExpandedTimelineId(isExpanded ? null : c.id)}
                            title="View Stage Timestamps & Audit Timeline"
                          >
                            <Clock size={13} />
                          </button>
                          <button
                            type="button"
                            className="btn btn-outline-primary"
                            onClick={() => {
                              setInterviewCand(c);
                              setInterviewForm({
                                interview_date: "",
                                interview_mode: c.interview_mode || "Video",
                                interview_panel_ids: [],
                                interview_panel_extra: c.interview_panel || "",
                              });
                            }}
                            title="Schedule Interview"
                          >
                            <Calendar size={13} />
                          </button>
                          {!c.converted_employee && (
                            <button
                              type="button"
                              className="btn btn-outline-info"
                              onClick={() => openOfferRollout(c)}
                              title={off ? "Revise / Re-release Offer Letter" : "Release Offer Letter & Compensation"}
                            >
                              <FileCheck size={13} className="me-1" /> {off ? "Revise Offer" : "Release Offer"}
                            </button>
                          )}
                          {c.converted_employee ? (
                            <Link to={`/company/employees/${c.converted_employee}`} className="btn btn-outline-success">
                              {c.converted_employee_code}
                            </Link>
                          ) : (
                            <button
                              type="button"
                              className={`btn ${offerAccepted ? "btn-success" : "btn-outline-success"}`}
                              onClick={() => convertToEmployee(c)}
                              title={offerAccepted ? "Offer Accepted — Process Onboarding & Apply Compensation" : "Convert to Onboarding Employee"}
                            >
                              {offerAccepted ? <CheckCircle2 size={13} className="me-1" /> : <UserCheck size={13} className="me-1" />}
                              {offerAccepted ? "Process Hire" : "Convert"}
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                    {isExpanded && (
                      <tr>
                        <td colSpan={6} className="bg-body-tertiary p-3">
                          <div className="d-flex justify-content-between align-items-center mb-2">
                            <span className="small fw-bold d-inline-flex align-items-center gap-1">
                              <Clock size={14} className="text-primary" />
                              Recruitment Stage Timeline — {c.full_name}
                            </span>
                            <button
                              type="button"
                              className="btn btn-xs btn-sm btn-outline-secondary py-0 px-2"
                              onClick={() => setExpandedTimelineId(null)}
                            >
                              Close
                            </button>
                          </div>
                          {history.length === 0 ? (
                            <div className="small text-muted">
                              Applied on {c.created_at ? new Date(c.created_at).toLocaleString() : "—"} (no additional stage transitions recorded yet).
                            </div>
                          ) : (
                            <div className="table-responsive">
                              <table className="table table-sm table-borderless mb-0 align-middle" style={{ fontSize: "0.78rem" }}>
                                <thead>
                                  <tr className="border-bottom text-muted">
                                    <th>Stage</th>
                                    <th>Transition</th>
                                    <th>Timestamp</th>
                                    <th>Duration from Prev</th>
                                    <th>Updated By</th>
                                    <th>Notes</th>
                                  </tr>
                                </thead>
                                <tbody>
                                  {history.map((h: any, idx: number) => {
                                    const delta = idx > 0 ? formatStageDelta(history[idx - 1].changed_at, h.changed_at) : "";
                                    return (
                                      <tr key={h.id} className="border-bottom">
                                        <td><StatusBadge status={h.to_stage} /></td>
                                        <td className="text-muted">
                                          {h.from_stage ? `${h.from_stage} → ${h.to_stage}` : `Initial: ${h.to_stage}`}
                                        </td>
                                        <td className="fw-medium">{new Date(h.changed_at).toLocaleString()}</td>
                                        <td>
                                          {delta ? <span className="badge bg-secondary-subtle text-body">+{delta}</span> : "—"}
                                        </td>
                                        <td>{h.changed_by_name || "Candidate / System"}</td>
                                        <td className="text-muted">{h.notes || "—"}</td>
                                      </tr>
                                    );
                                  })}
                                </tbody>
                              </table>
                            </div>
                          )}
                        </td>
                      </tr>
                    )}
                  </React.Fragment>
                );
              })}
              {filteredCandidates.length === 0 && (
                <tr>
                  <td colSpan={6} className="text-center text-muted py-4 small">
                    No candidates match the selected filter.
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
