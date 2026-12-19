import React, { useEffect, useState } from "react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";
import { PhoneInput } from "../../components/PhoneInput";

const STAGES = ["Applied", "Screening", "Interview", "Offered", "Hired", "Rejected"];

export const RecruitmentPage: React.FC = () => {
  const [jobs, setJobs] = useState<any[]>([]);
  const [candidates, setCandidates] = useState<any[]>([]);
  const [jobForm, setJobForm] = useState({ title: "", code: "", location: "Mumbai", openings_count: 1 });
  const [candForm, setCandForm] = useState({ job_posting: "", full_name: "", email: "", phone: "", experience_years: "3.0" });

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
    await api.post("/company/ops/candidates/", { ...candForm, job_posting: Number(candForm.job_posting) });
    setCandForm({ ...candForm, full_name: "", email: "", phone: "" });
    load();
  };

  const moveStage = async (id: number, stage: string) => {
    await api.post(`/company/ops/candidates/${id}/move-stage/`, { stage });
    load();
  };

  return (
    <div>
      <h4 className="fw-bold mb-1">Recruitment &amp; Applicant Tracking</h4>
      <p className="text-muted small mb-4">Manage open positions and candidate hiring stages</p>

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
              <div className="col-3"><input type="number" step="0.5" className="form-control form-control-sm" placeholder="Exp (yrs)" value={candForm.experience_years} onChange={(e) => setCandForm({ ...candForm, experience_years: e.target.value })} /></div>
              <div className="col-3"><button type="submit" disabled={!jobs.length} className="btn btn-sm btn-primary w-100">Add</button></div>
            </form>
          </div>
        </div>
      </div>

      <div className="r2s-card p-4">
        <h6 className="fw-bold mb-3">Candidate Pipeline</h6>
        <table className="table table-sm align-middle mb-0">
          <thead className="table-light"><tr><th>Candidate</th><th>Job</th><th>Exp</th><th>Stage</th><th>Move Stage</th></tr></thead>
          <tbody>
            {candidates.map((c) => (
              <tr key={c.id}>
                <td><div className="small fw-semibold">{c.full_name}</div><div className="text-muted" style={{ fontSize: "0.72rem" }}>{c.email}{c.phone ? ` · ${c.phone}` : ""}</div></td>
                <td className="small">{c.job_title}</td>
                <td className="small">{c.experience_years}y</td>
                <td><StatusBadge status={c.stage === "Hired" ? "Active" : c.stage === "Rejected" ? "Suspended" : "Trial"} /></td>
                <td>
                  <select className="form-select form-select-sm" style={{ width: 140 }} value={c.stage} onChange={(e) => moveStage(c.id, e.target.value)}>
                    {STAGES.map((s) => <option key={s} value={s}>{s}</option>)}
                  </select>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
