import React, { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ArrowLeft, Calendar, UserCheck, X } from "lucide-react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";
import { PhoneInput } from "../../components/PhoneInput";

const STAGES = ["Applied", "Screening", "Interview", "Offered", "Hired", "Rejected"];
const GENDERS = ["Male", "Female", "Other", "Prefer not to say"];

export const RecruitmentPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const initialJobFilter = searchParams.get("job") || "";

  const [jobs, setJobs] = useState<any[]>([]);
  const [candidates, setCandidates] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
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
  const [interviewCand, setInterviewCand] = useState<any | null>(null);
  const [interviewForm, setInterviewForm] = useState({
    interview_date: "",
    interview_mode: "Video",
    interview_panel_ids: [] as number[],
    interview_panel_extra: "",
  });
  const [panelPickerId, setPanelPickerId] = useState("");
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

  const convertToEmployee = async (cand: any) => {
    setMsg("");
    setErr("");
    try {
      const res = await api.post(`/company/ops/candidates/${cand.id}/convert-to-employee/`, {});
      setMsg(`Converted ${cand.full_name} to Onboarding Employee (${res.data.employee_code}).`);
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to convert candidate to employee.");
    }
  };

  const filteredCandidates = useMemo(() => {
    return candidates.filter((c) => {
      if (jobFilter && String(c.job_posting) !== jobFilter) return false;
      if (stageFilter && c.stage !== stageFilter) return false;
      return true;
    });
  }, [candidates, jobFilter, stageFilter]);

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">Applicant Tracking &amp; Interviews</h4>
          <p className="text-muted small mb-0">
            Add candidates, manage interview panels from your employee directory, and convert hires to onboarding
          </p>
        </div>
        <Link to="/company/recruitment/jobs" className="btn btn-sm btn-outline-secondary d-inline-flex align-items-center gap-1">
          <ArrowLeft size={14} /> Manage Job Openings
        </Link>
      </div>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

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
                  <option key={j.id} value={j.id}>
                    {j.code} · {j.title}
                  </option>
                ))}
              </select>
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-medium mb-1">Candidate Full Name *</label>
              <input
                className="form-control form-control-sm"
                placeholder="e.g., Ananya Iyer"
                required
                value={candForm.full_name}
                onChange={(e) => setCandForm({ ...candForm, full_name: e.target.value })}
              />
            </div>
            <div className="col-md-4">
              <label className="form-label small fw-medium mb-1">Email Address *</label>
              <input
                type="email"
                className="form-control form-control-sm"
                placeholder="candidate@email.com"
                required
                value={candForm.email}
                onChange={(e) => setCandForm({ ...candForm, email: e.target.value })}
              />
            </div>

            <div className="col-md-4">
              <label className="form-label small fw-medium mb-1">Phone Number</label>
              <PhoneInput size="sm" value={candForm.phone} onChange={(val) => setCandForm({ ...candForm, phone: val })} />
            </div>
            <div className="col-md-2">
              <label className="form-label small fw-medium mb-1">Gender</label>
              <select
                className="form-select form-select-sm"
                value={candForm.gender}
                onChange={(e) => setCandForm({ ...candForm, gender: e.target.value })}
              >
                <option value="">-- Select Gender --</option>
                {GENDERS.map((g) => (
                  <option key={g} value={g}>
                    {g}
                  </option>
                ))}
              </select>
            </div>
            <div className="col-md-2">
              <label className="form-label small fw-medium mb-1">Experience (Years)</label>
              <input
                type="number"
                step="0.5"
                min="0"
                className="form-control form-control-sm"
                placeholder="e.g., 3.5"
                value={candForm.experience_years}
                onChange={(e) => setCandForm({ ...candForm, experience_years: e.target.value })}
              />
            </div>
            <div className="col-md-3">
              <label className="form-label small fw-medium mb-1">Resume (PDF / DOC)</label>
              <input
                type="file"
                accept=".pdf,.doc,.docx"
                className="form-control form-control-sm"
                onChange={(e) => setResumeFile(e.target.files?.[0] || null)}
              />
            </div>
            <div className="col-md-1">
              <button type="submit" className="btn btn-sm btn-primary w-100">
                Add
              </button>
            </div>
          </form>
        )}
      </div>

      {interviewCand && (
        <form onSubmit={scheduleInterview} className="r2s-card p-3 mb-4 border border-primary-subtle">
          <h6 className="fw-bold mb-2">Schedule Interview — {interviewCand.full_name}</h6>
          <div className="row g-2 align-items-end">
            <div className="col-md-3">
              <label className="form-label small mb-1">Date &amp; Time *</label>
              <input
                type="datetime-local"
                required
                className="form-control form-control-sm"
                value={interviewForm.interview_date}
                onChange={(e) => setInterviewForm({ ...interviewForm, interview_date: e.target.value })}
              />
            </div>
            <div className="col-md-2">
              <label className="form-label small mb-1">Mode</label>
              <select
                className="form-select form-select-sm"
                value={interviewForm.interview_mode}
                onChange={(e) => setInterviewForm({ ...interviewForm, interview_mode: e.target.value })}
              >
                <option value="Video">Video</option>
                <option value="In-Person">In-Person</option>
                <option value="Phone">Phone</option>
              </select>
            </div>
            <div className="col-md-4">
              <label className="form-label small mb-1">Interview Panel (from Employee Directory)</label>
              <select
                className="form-select form-select-sm"
                value={panelPickerId}
                onChange={(e) => addPanelist(e.target.value)}
              >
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
                  <span
                    key={eid}
                    className="badge rounded-pill d-inline-flex align-items-center gap-1 px-2 py-1"
                    style={{ backgroundColor: "rgba(37, 99, 235, 0.12)", color: "#1d4ed8", fontSize: "0.76rem" }}
                  >
                    <span>{emp.full_name} ({emp.employee_code})</span>
                    <button
                      type="button"
                      className="btn btn-link p-0 border-0 text-danger lh-1"
                      onClick={() => removePanelist(eid)}
                      aria-label={`Remove ${emp.full_name}`}
                    >
                      <X size={12} />
                    </button>
                  </span>
                );
              })}
            </div>
          ) : (
            <div className="mt-2">
              <input
                className="form-control form-control-sm"
                placeholder="Or enter panelist names manually if external"
                value={interviewForm.interview_panel_extra}
                onChange={(e) => setInterviewForm({ ...interviewForm, interview_panel_extra: e.target.value })}
              />
            </div>
          )}
        </form>
      )}

      <div className="r2s-card p-4">
        <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
          <h6 className="fw-bold mb-0">Candidate Pipeline ({filteredCandidates.length})</h6>
          <div className="d-flex flex-wrap gap-2">
            <select
              className="form-select form-select-sm"
              style={{ width: 200 }}
              value={jobFilter}
              onChange={(e) => setJobFilter(e.target.value)}
            >
              <option value="">All Job Openings</option>
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.code} · {j.title}
                </option>
              ))}
            </select>
            <select
              className="form-select form-select-sm"
              style={{ width: 150 }}
              value={stageFilter}
              onChange={(e) => setStageFilter(e.target.value)}
            >
              <option value="">All Stages</option>
              {STAGES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="table-responsive">
          <table className="table table-sm align-middle mb-0">
            <thead className="table-light">
              <tr>
                <th>Candidate</th>
                <th>Job / Interview</th>
                <th>Resume</th>
                <th>Stage</th>
                <th>Move Stage</th>
                <th className="text-end">Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredCandidates.map((c) => (
                <tr key={c.id}>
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
                    <div>{c.job_title}</div>
                    {c.interview_date && (
                      <div className="text-muted" style={{ fontSize: "0.72rem" }}>
                        {c.interview_mode}: {new Date(c.interview_date).toLocaleString()} {c.interview_panel ? `(${c.interview_panel})` : ""}
                      </div>
                    )}
                  </td>
                  <td className="small">
                    {c.resume ? <a href={c.resume} target="_blank" rel="noreferrer" className="text-decoration-none">View</a> : "—"}
                  </td>
                  <td><StatusBadge status={c.stage === "Hired" ? "Active" : c.stage === "Rejected" ? "Suspended" : "Trial"} /></td>
                  <td>
                    <select className="form-select form-select-sm" style={{ width: 135 }} value={c.stage} onChange={(e) => moveStage(c.id, e.target.value)}>
                      {STAGES.map((s) => <option key={s} value={s}>{s}</option>)}
                    </select>
                  </td>
                  <td className="text-end">
                    <div className="btn-group btn-group-sm">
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
                      {c.converted_employee ? (
                        <Link to={`/company/employees/${c.converted_employee}`} className="btn btn-outline-success">
                          {c.converted_employee_code}
                        </Link>
                      ) : (
                        <button type="button" className="btn btn-outline-success" onClick={() => convertToEmployee(c)} title="Convert to Employee">
                          <UserCheck size={13} className="me-1" /> Convert
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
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
