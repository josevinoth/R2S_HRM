import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Calendar, UserCheck } from "lucide-react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";
import { PhoneInput } from "../../components/PhoneInput";

const STAGES = ["Applied", "Screening", "Interview", "Offered", "Hired", "Rejected"];

export const RecruitmentPage: React.FC = () => {
  const [jobs, setJobs] = useState<any[]>([]);
  const [candidates, setCandidates] = useState<any[]>([]);
  const [jobForm, setJobForm] = useState({ title: "", code: "", location: "Mumbai", openings_count: 1 });
  const [candForm, setCandForm] = useState({ job_posting: "", full_name: "", email: "", phone: "", experience_years: "3.0" });
  const [resumeFile, setResumeFile] = useState<File | null>(null);
  const [interviewCand, setInterviewCand] = useState<any | null>(null);
  const [interviewForm, setInterviewForm] = useState({ interview_date: "", interview_mode: "Video", interview_panel: "" });
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = () => {
    api.get("/company/ops/jobs/").then((res) => {
      const list = res.data.results || [];
      setJobs(list);
      if (list.length && !candForm.job_posting) setCandForm((f) => ({ ...f, job_posting: String(list[0].id) }));
    });
    api.get("/company/ops/candidates/").then((res) => setCandidates(res.data.results || []));
  };

  useEffect(() => {
    load();
  }, []);

  const createJob = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/company/ops/jobs/", jobForm);
    setJobForm({ title: "", code: "", location: "Mumbai", openings_count: 1 });
    load();
  };

  const addCandidate = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      const fd = new FormData();
      fd.append("job_posting", String(Number(candForm.job_posting)));
      fd.append("full_name", candForm.full_name);
      fd.append("email", candForm.email);
      fd.append("phone", candForm.phone);
      fd.append("experience_years", candForm.experience_years);
      if (resumeFile) fd.append("resume", resumeFile);

      await api.post("/company/ops/candidates/", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setCandForm({ ...candForm, full_name: "", email: "", phone: "" });
      setResumeFile(null);
      setMsg("Candidate added to pipeline.");
      load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to add candidate.");
    }
  };

  const moveStage = async (id: number, stage: string) => {
    await api.post(`/company/ops/candidates/${id}/move-stage/`, { stage });
    load();
  };

  const scheduleInterview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!interviewCand) return;
    await api.post(`/company/ops/candidates/${interviewCand.id}/schedule-interview/`, interviewForm);
    setMsg(`Interview scheduled for ${interviewCand.full_name}.`);
    setInterviewCand(null);
    load();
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

  return (
    <div>
      <h4 className="fw-bold mb-1">Recruitment &amp; Applicant Tracking</h4>
      <p className="text-muted small mb-4">Manage open positions, resumes, interviews, and candidate-to-employee conversion</p>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      <div className="row g-4 mb-4">
        <div className="col-lg-6">
          <div className="r2s-card p-4 h-100">
            <h6 className="fw-bold mb-3">Job Openings</h6>
            <form onSubmit={createJob} className="row g-2 mb-3">
              <div className="col-4"><input className="form-control form-control-sm" placeholder="Job Title" required value={jobForm.title} onChange={(e) => setJobForm({ ...jobForm, title: e.target.value })} /></div>
              <div className="col-3"><input className="form-control form-control-sm" placeholder="Code" required value={jobForm.code} onChange={(e) => setJobForm({ ...jobForm, code: e.target.value.toUpperCase() })} /></div>
              <div className="col-3"><input className="form-control form-control-sm" placeholder="Location" value={jobForm.location} onChange={(e) => setJobForm({ ...jobForm, location: e.target.value })} /></div>
              <div className="col-2"><button type="submit" className="btn btn-sm btn-primary w-100">Post</button></div>
            </form>
            <table className="table table-sm mb-0">
              <thead className="table-light"><tr><th>Code</th><th>Title</th><th>Location</th><th>Candidates</th><th>Status</th></tr></thead>
              <tbody>
                {jobs.map((j) => (
                  <tr key={j.id}>
                    <td className="small fw-semibold">{j.code}</td>
                    <td className="small">{j.title}</td>
                    <td className="small">{j.location}</td>
                    <td className="small">{j.candidate_count}</td>
                    <td><StatusBadge status={j.status === "Open" ? "Active" : j.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="col-lg-6">
          <div className="r2s-card p-4 h-100">
            <h6 className="fw-bold mb-3">Add Candidate</h6>
            <form onSubmit={addCandidate} className="row g-2">
              <div className="col-6">
                <select className="form-select form-select-sm" value={candForm.job_posting} onChange={(e) => setCandForm({ ...candForm, job_posting: e.target.value })}>
                  {jobs.map((j) => <option key={j.id} value={j.id}>{j.title}</option>)}
                </select>
              </div>
              <div className="col-6"><input className="form-control form-control-sm" placeholder="Candidate Name *" required value={candForm.full_name} onChange={(e) => setCandForm({ ...candForm, full_name: e.target.value })} /></div>
              <div className="col-6"><input type="email" className="form-control form-control-sm" placeholder="Email *" required value={candForm.email} onChange={(e) => setCandForm({ ...candForm, email: e.target.value })} /></div>
              <div className="col-6"><PhoneInput size="sm" value={candForm.phone} onChange={(val) => setCandForm({ ...candForm, phone: val })} /></div>
              <div className="col-4"><input type="number" step="0.5" className="form-control form-control-sm" placeholder="Exp (yrs)" value={candForm.experience_years} onChange={(e) => setCandForm({ ...candForm, experience_years: e.target.value })} /></div>
              <div className="col-5"><input type="file" accept=".pdf,.doc,.docx" className="form-control form-control-sm" onChange={(e) => setResumeFile(e.target.files?.[0] || null)} /></div>
              <div className="col-3"><button type="submit" disabled={!jobs.length} className="btn btn-sm btn-primary w-100">Add</button></div>
            </form>
          </div>
        </div>
      </div>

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
              <label className="form-label small mb-1">Interview Panel</label>
              <input className="form-control form-control-sm" placeholder="Panelist names" value={interviewForm.interview_panel} onChange={(e) => setInterviewForm({ ...interviewForm, interview_panel: e.target.value })} />
            </div>
            <div className="col-md-3 d-flex gap-2">
              <button type="submit" className="btn btn-sm btn-primary flex-grow-1">Save</button>
              <button type="button" className="btn btn-sm btn-outline-secondary" onClick={() => setInterviewCand(null)}>Cancel</button>
            </div>
          </div>
        </form>
      )}

      <div className="r2s-card p-4">
        <h6 className="fw-bold mb-3">Candidate Pipeline</h6>
        <table className="table table-sm align-middle mb-0">
          <thead className="table-light"><tr><th>Candidate</th><th>Job / Interview</th><th>Resume</th><th>Stage</th><th>Move Stage</th><th className="text-end">Actions</th></tr></thead>
          <tbody>
            {candidates.map((c) => (
              <tr key={c.id}>
                <td>
                  <div className="small fw-semibold">{c.full_name}</div>
                  <div className="text-muted" style={{ fontSize: "0.72rem" }}>{c.email}{c.phone ? ` · ${c.phone}` : ""} · {c.experience_years}y</div>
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
                      onClick={() => { setInterviewCand(c); setInterviewForm({ interview_date: "", interview_mode: c.interview_mode || "Video", interview_panel: c.interview_panel || "" }); }}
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
          </tbody>
        </table>
      </div>
    </div>
  );
};
