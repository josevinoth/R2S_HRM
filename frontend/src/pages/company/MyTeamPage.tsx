import React, { useCallback, useEffect, useState } from "react";
import { CalendarDays, Clock, Users } from "lucide-react";
import api from "../../services/api";
import { StatusBadge } from "../../components/StatusBadge";

export const MyTeamPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = useCallback(async () => {
    try {
      const res = await api.get("/company/hr/ess/team/");
      setData(res.data);
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to load team details.");
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const reviewLeave = async (id: number, approve: boolean) => {
    setMsg("");
    setErr("");
    try {
      await api.post(`/company/leaves/requests/${id}/review/`, { approve });
      setMsg(approve ? "Team leave request approved." : "Team leave request rejected.");
      await load();
    } catch (error: any) {
      setErr(error.response?.data?.error?.message || "Failed to update leave request.");
    }
  };

  if (!data && !err) {
    return (
      <div className="text-center py-5">
        <div className="spinner-border text-primary" />
      </div>
    );
  }

  const members = data?.team_members || [];
  const attMap = new Map<number, any>((data?.today_attendance || []).map((a: any) => [a.employee_id, a]));
  const teamLeaves = data?.team_leaves || [];

  return (
    <div>
      <div className="mb-4">
        <h4 className="fw-bold mb-1 d-flex align-items-center gap-2">
          <Users size={22} className="text-primary" /> My Team
        </h4>
        <p className="text-muted small mb-0">
          Direct reports and department team visibility, daily attendance, and leave approvals ({members.length} team member(s))
        </p>
      </div>

      {msg && <div className="alert alert-success py-2 small">{msg}</div>}
      {err && <div className="alert alert-danger py-2 small">{err}</div>}

      <div className="row g-4">
        <div className="col-lg-7">
          <div className="r2s-card p-4 h-100">
            <h6 className="fw-bold mb-3 d-flex align-items-center gap-2">
              <Clock size={16} className="text-primary" /> Team Directory &amp; Today&apos;s Attendance
            </h6>
            <div className="table-responsive">
              <table className="table table-sm align-middle mb-0">
                <thead className="table-light">
                  <tr>
                    <th>Employee</th>
                    <th>Department / Role</th>
                    <th>Today&apos;s Attendance</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {members.map((m: any) => {
                    const att = attMap.get(m.id);
                    return (
                      <tr key={m.id}>
                        <td className="small">
                          <div className="fw-semibold">{m.full_name}</div>
                          <div className="text-muted" style={{ fontSize: "0.72rem" }}>
                            {m.employee_code} · {m.email}
                          </div>
                        </td>
                        <td className="small">
                          <div>{m.department_name || "—"}</div>
                          <div className="text-muted" style={{ fontSize: "0.72rem" }}>{m.designation_title || "—"}</div>
                        </td>
                        <td className="small">
                          {att ? (
                            <StatusBadge status={att.status === "Present" ? "Active" : att.status === "Late" ? "Pending" : att.status} />
                          ) : (
                            <span className="text-muted">Not Checked In</span>
                          )}
                        </td>
                        <td><StatusBadge status={m.employment_status} /></td>
                      </tr>
                    );
                  })}
                  {members.length === 0 && (
                    <tr>
                      <td colSpan={4} className="text-center text-muted small py-4">
                        No direct reports or department team members assigned to you yet.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <div className="col-lg-5">
          <div className="r2s-card p-4 h-100">
            <h6 className="fw-bold mb-3 d-flex align-items-center gap-2">
              <CalendarDays size={16} className="text-success" /> Team Leave Requests &amp; Upcoming Leaves
            </h6>
            <div className="table-responsive">
              <table className="table table-sm align-middle mb-0">
                <thead className="table-light">
                  <tr>
                    <th>Employee</th>
                    <th>Dates</th>
                    <th>Status</th>
                    <th className="text-end">Action</th>
                  </tr>
                </thead>
                <tbody>
                  {teamLeaves.map((lr: any) => (
                    <tr key={lr.id}>
                      <td className="small">
                        <div className="fw-semibold">{lr.employee_name}</div>
                        <div className="text-muted" style={{ fontSize: "0.72rem" }}>
                          {lr.leave_type_name} ({lr.total_days}d)
                        </div>
                      </td>
                      <td className="small">{lr.start_date} → {lr.end_date}</td>
                      <td>
                        <StatusBadge status={lr.status === "Approved" ? "Active" : lr.status} />
                      </td>
                      <td className="text-end">
                        {lr.can_review && (
                          <div className="btn-group btn-group-sm">
                            <button onClick={() => reviewLeave(lr.id, true)} className="btn btn-outline-success">Approve</button>
                            <button onClick={() => reviewLeave(lr.id, false)} className="btn btn-outline-danger">Reject</button>
                          </div>
                        )}
                      </td>
                    </tr>
                  ))}
                  {teamLeaves.length === 0 && (
                    <tr>
                      <td colSpan={4} className="text-center text-muted small py-4">
                        No pending or upcoming team leaves.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
