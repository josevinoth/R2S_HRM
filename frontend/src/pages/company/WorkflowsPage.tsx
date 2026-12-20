import React, { useCallback, useEffect, useState } from "react";
import { BellRing, CheckCircle2, GitMerge, Plus, Trash2, XCircle } from "lucide-react";
import api from "../../services/api";
import { useAuth } from "../../contexts/AuthContext";
import { StatusBadge } from "../../components/StatusBadge";

const ROLE_OPTIONS = [
  { code: "REPORTING_MANAGER", label: "Reporting Manager" },
  { code: "DEPARTMENT_MANAGER", label: "Department Manager" },
  { code: "HR_ADMIN", label: "HR Admin" },
  { code: "HR_EXECUTIVE", label: "HR Executive" },
  { code: "PAYROLL_ADMIN", label: "Payroll Admin" },
  { code: "FINANCE_USER", label: "Finance User" },
  { code: "COMPANY_ADMIN", label: "Company Admin" },
];

const MODULE_OPTIONS = ["Leave", "Attendance", "Expense", "Loan", "Onboarding", "Offboarding", "Salary Revision"];

export const WorkflowsPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const canConfigure = hasPermission("manage_company_settings");

  const [tab, setTab] = useState<"approvals" | "config">("approvals");
  const [workflows, setWorkflows] = useState<any[]>([]);
  const [approvals, setApprovals] = useState<any[]>([]);
  const [departments, setDepartments] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const [wfForm, setWfForm] = useState({
    name: "",
    module: "Expense",
    department: "",
    min_amount: "0.00",
    max_amount: "",
  });
  const [steps, setSteps] = useState<{ approver_role_code: string; approver_label: string }[]>([
    { approver_role_code: "REPORTING_MANAGER", approver_label: "Reporting Manager" },
    { approver_role_code: "FINANCE_USER", approver_label: "Finance Approval" },
  ]);

  const [reqForm, setReqForm] = useState({
    module: "Expense",
    record_reference: "",
    employee: "",
    amount: "0.00",
    summary: "",
  });

  const loadAll = useCallback(async () => {
    try {
      const [wfRes, appRes, deptRes, empRes] = await Promise.all([
        api.get("/company/ops/workflows/"),
        api.get("/company/ops/workflow-approvals/"),
        api.get("/company/hr/departments/"),
        api.get("/company/hr/employees/"),
      ]);
      setWorkflows(wfRes.data.results || []);
      setApprovals(appRes.data.results || []);
      setDepartments(deptRes.data.results || []);
      setEmployees(empRes.data.results || []);
    } catch {
      setErr("Failed to load workflow rules and approvals.");
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const createWorkflow = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      await api.post("/company/ops/workflows/", {
        ...wfForm,
        department: wfForm.department ? Number(wfForm.department) : null,
        max_amount: wfForm.max_amount ? wfForm.max_amount : null,
        steps: steps.map((s, idx) => ({ step_order: idx + 1, ...s })),
      });
      setMsg("Multi-level workflow rule created.");
      setWfForm({ name: "", module: "Expense", department: "", min_amount: "0.00", max_amount: "" });
      await loadAll();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to create workflow.");
    }
  };

  const deleteWorkflow = async (id: number) => {
    setMsg("");
    setErr("");
    try {
      await api.delete(`/company/ops/workflows/${id}/`);
      setMsg("Workflow deleted.");
      await loadAll();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Cannot delete workflow with existing approvals.");
    }
  };

  const startApproval = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      await api.post("/company/ops/workflow-approvals/", {
        ...reqForm,
        employee: reqForm.employee ? Number(reqForm.employee) : undefined,
      });
      setMsg("Multi-level approval request initiated.");
      setReqForm({ module: "Expense", record_reference: "", employee: "", amount: "0.00", summary: "" });
      await loadAll();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to launch workflow approval.");
    }
  };

  const decideStep = async (id: number, approve: boolean) => {
    setMsg("");
    setErr("");
    try {
      const res = await api.post(`/company/ops/workflow-approvals/${id}/decide/`, { approve });
      const d = res.data.data;
      setMsg(
        d.status === "Pending"
          ? `Step approved! Routed to Step ${d.current_step} of ${d.total_steps}.`
          : `Approval finalized as ${d.status}.`
      );
      await loadAll();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Step decision failed.");
    }
  };

  const runDailyAlerts = async () => {
    setMsg("");
    setErr("");
    try {
      const res = await api.post("/company/ops/workflows/run-daily-alerts/", {});
      setMsg(`HR daily reminder alerts dispatched (${res.data.alerts_created} notification(s) generated).`);
    } catch {
      setErr("Failed to run daily HR reminders.");
    }
  };

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">Workflows &amp; Multi-Level Approvals</h4>
          <p className="text-muted small mb-0">Configure multi-stage role, department, and amount-based approval chains &amp; HR alerts</p>
        </div>
        {canConfigure && (
          <button onClick={runDailyAlerts} className="btn btn-sm btn-outline-primary d-flex align-items-center gap-1">
            <BellRing size={15} /> Run Daily HR Reminders Now
          </button>
        )}
      </div>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      <ul className="nav nav-tabs mb-3">
        <li className="nav-item">
          <button className={`nav-link ${tab === "approvals" ? "active fw-semibold" : ""}`} onClick={() => setTab("approvals")}>
            Approval Queue ({approvals.length})
          </button>
        </li>
        {canConfigure && (
          <li className="nav-item">
            <button className={`nav-link ${tab === "config" ? "active fw-semibold" : ""}`} onClick={() => setTab("config")}>
              <GitMerge size={15} className="me-1" /> Workflow Rules ({workflows.length})
            </button>
          </li>
        )}
      </ul>

      {tab === "approvals" && (
        <div className="row g-4">
          <div className="col-lg-4">
            <form onSubmit={startApproval} className="r2s-card p-3">
              <h6 className="fw-bold mb-3">Submit Multi-Step Approval</h6>
              <div className="row g-2">
                <div className="col-12">
                  <select className="form-select form-select-sm" value={reqForm.module} onChange={(e) => setReqForm({ ...reqForm, module: e.target.value })}>
                    {MODULE_OPTIONS.map((m) => <option key={m} value={m}>{m}</option>)}
                  </select>
                </div>
                <div className="col-12">
                  <select className="form-select form-select-sm" value={reqForm.employee} onChange={(e) => setReqForm({ ...reqForm, employee: e.target.value })}>
                    <option value="">My Profile / Select Employee</option>
                    {employees.map((emp) => <option key={emp.id} value={emp.id}>{emp.employee_code} - {emp.full_name}</option>)}
                  </select>
                </div>
                <div className="col-7">
                  <input className="form-control form-control-sm" placeholder="Record Ref (e.g. EXP-101) *" required value={reqForm.record_reference} onChange={(e) => setReqForm({ ...reqForm, record_reference: e.target.value })} />
                </div>
                <div className="col-5">
                  <input type="number" step="0.01" className="form-control form-control-sm" placeholder="Amount ₹" value={reqForm.amount} onChange={(e) => setReqForm({ ...reqForm, amount: e.target.value })} />
                </div>
                <div className="col-12">
                  <textarea className="form-control form-control-sm" rows={2} placeholder="Summary / Notes" value={reqForm.summary} onChange={(e) => setReqForm({ ...reqForm, summary: e.target.value })} />
                </div>
                <div className="col-12">
                  <button type="submit" className="btn btn-sm btn-primary w-100">Route for Approval</button>
                </div>
              </div>
            </form>
          </div>

          <div className="col-lg-8">
            <div className="r2s-card p-3">
              <table className="table table-sm align-middle mb-0">
                <thead className="table-light">
                  <tr>
                    <th>Module / Ref</th>
                    <th>Workflow</th>
                    <th>Amount</th>
                    <th>Step</th>
                    <th>Status</th>
                    <th className="text-end">Decision</th>
                  </tr>
                </thead>
                <tbody>
                  {approvals.map((a) => (
                    <tr key={a.id}>
                      <td className="small">
                        <div className="fw-semibold">{a.module} · {a.record_reference}</div>
                        <div className="text-muted" style={{ fontSize: "0.75rem" }}>{a.employee_name || "Self"} {a.summary ? `· ${a.summary}` : ""}</div>
                      </td>
                      <td className="small">{a.workflow_name}</td>
                      <td className="small">₹{a.amount}</td>
                      <td className="small fw-semibold">Step {a.current_step} / {a.total_steps}</td>
                      <td><StatusBadge status={a.status} /></td>
                      <td className="text-end">
                        {a.status === "Pending" && (
                          <div className="btn-group btn-group-sm">
                            <button className="btn btn-outline-success" onClick={() => decideStep(a.id, true)} title="Approve Current Step">
                              <CheckCircle2 size={14} className="me-1" /> Approve Step
                            </button>
                            <button className="btn btn-outline-danger" onClick={() => decideStep(a.id, false)} title="Reject">
                              <XCircle size={14} />
                            </button>
                          </div>
                        )}
                      </td>
                    </tr>
                  ))}
                  {approvals.length === 0 && (
                    <tr><td colSpan={6} className="text-center py-4 text-muted small">No multi-level approval requests yet.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {tab === "config" && canConfigure && (
        <div className="row g-4">
          <div className="col-lg-5">
            <form onSubmit={createWorkflow} className="r2s-card p-3">
              <h6 className="fw-bold mb-3">Configure Workflow Chain</h6>
              <div className="row g-2">
                <div className="col-7">
                  <input className="form-control form-control-sm" placeholder="Workflow Name *" required value={wfForm.name} onChange={(e) => setWfForm({ ...wfForm, name: e.target.value })} />
                </div>
                <div className="col-5">
                  <select className="form-select form-select-sm" value={wfForm.module} onChange={(e) => setWfForm({ ...wfForm, module: e.target.value })}>
                    {MODULE_OPTIONS.map((m) => <option key={m} value={m}>{m}</option>)}
                  </select>
                </div>
                <div className="col-12">
                  <select className="form-select form-select-sm" value={wfForm.department} onChange={(e) => setWfForm({ ...wfForm, department: e.target.value })}>
                    <option value="">All Departments</option>
                    {departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
                  </select>
                </div>
                <div className="col-6">
                  <label className="form-label small mb-1">Min Amount (₹)</label>
                  <input type="number" className="form-control form-control-sm" value={wfForm.min_amount} onChange={(e) => setWfForm({ ...wfForm, min_amount: e.target.value })} />
                </div>
                <div className="col-6">
                  <label className="form-label small mb-1">Max Amount (Opt.)</label>
                  <input type="number" className="form-control form-control-sm" value={wfForm.max_amount} onChange={(e) => setWfForm({ ...wfForm, max_amount: e.target.value })} />
                </div>
                <div className="col-12 mt-2">
                  <div className="d-flex justify-content-between align-items-center mb-1">
                    <span className="small fw-semibold">Approval Steps (in order)</span>
                    <button
                      type="button"
                      className="btn btn-sm btn-outline-secondary py-0"
                      onClick={() => setSteps([...steps, { approver_role_code: "HR_ADMIN", approver_label: "HR Review" }])}
                    >
                      + Step
                    </button>
                  </div>
                  {steps.map((s, idx) => (
                    <div key={idx} className="row g-1 mb-1 align-items-center">
                      <div className="col-1 small fw-bold">{idx + 1}.</div>
                      <div className="col-5">
                        <select
                          className="form-select form-select-sm"
                          value={s.approver_role_code}
                          onChange={(e) => {
                            const next = [...steps];
                            next[idx].approver_role_code = e.target.value;
                            setSteps(next);
                          }}
                        >
                          {ROLE_OPTIONS.map((r) => <option key={r.code} value={r.code}>{r.label}</option>)}
                        </select>
                      </div>
                      <div className="col-5">
                        <input
                          className="form-control form-control-sm"
                          placeholder="Step Label"
                          value={s.approver_label}
                          onChange={(e) => {
                            const next = [...steps];
                            next[idx].approver_label = e.target.value;
                            setSteps(next);
                          }}
                        />
                      </div>
                      <div className="col-1">
                        {steps.length > 1 && (
                          <button type="button" className="btn btn-sm btn-link text-danger p-0" onClick={() => setSteps(steps.filter((_, i) => i !== idx))}>
                            ×
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
                <div className="col-12 mt-2">
                  <button type="submit" className="btn btn-sm btn-primary w-100">
                    <Plus size={15} className="me-1" /> Save Workflow Rule
                  </button>
                </div>
              </div>
            </form>
          </div>

          <div className="col-lg-7">
            <div className="r2s-card p-3">
              <table className="table table-sm align-middle mb-0">
                <thead className="table-light">
                  <tr>
                    <th>Workflow</th>
                    <th>Scope</th>
                    <th>Steps</th>
                    <th className="text-end">Action</th>
                  </tr>
                </thead>
                <tbody>
                  {workflows.map((wf) => (
                    <tr key={wf.id}>
                      <td className="small">
                        <div className="fw-semibold">{wf.name}</div>
                        <span className="badge bg-info-subtle text-info">{wf.module}</span>
                      </td>
                      <td className="small text-muted">
                        {wf.department_name} · ₹{wf.min_amount}–{wf.max_amount || "∞"}
                      </td>
                      <td className="small">
                        {(wf.steps || []).map((s: any) => `${s.step_order}. ${s.approver_label}`).join(" → ")}
                      </td>
                      <td className="text-end">
                        <button className="btn btn-sm btn-outline-danger" onClick={() => deleteWorkflow(wf.id)} title="Delete Workflow">
                          <Trash2 size={13} />
                        </button>
                      </td>
                    </tr>
                  ))}
                  {workflows.length === 0 && (
                    <tr><td colSpan={4} className="text-center py-4 text-muted small">No custom workflows defined yet.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
