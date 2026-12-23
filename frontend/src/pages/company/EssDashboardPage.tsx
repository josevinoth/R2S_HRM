import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bell,
  CalendarDays,
  CheckCircle2,
  Clock,
  FileClock,
  FileText,
  IndianRupee,
  LogIn,
  LogOut,
  Megaphone,
  Receipt,
  UserCheck,
} from "lucide-react";
import api from "../../services/api";
import { useAuth } from "../../contexts/AuthContext";
import { StatCard } from "../../components/StatCard";
import { StatusBadge } from "../../components/StatusBadge";

export const EssDashboardPage: React.FC = () => {
  const { user, tenant, hasModule } = useAuth();
  const [profile, setProfile] = useState<any>(null);
  const [attendance, setAttendance] = useState<any>(null);
  const [leaves, setLeaves] = useState<any>(null);
  const [payroll, setPayroll] = useState<any>(null);
  const [notifications, setNotifications] = useState<any[]>([]);
  const [announcements, setAnnouncements] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [punchMsg, setPunchMsg] = useState("");
  const [punchErr, setPunchErr] = useState("");

  const loadAll = useCallback(async () => {
    setLoading(true);
    const jobs: Array<Promise<void>> = [
      api
        .get("/company/hr/ess/me/")
        .then((res) => setProfile(res.data))
        .catch(() => {}),
      api
        .get("/company/notifications/")
        .then((res) => setNotifications(res.data.results || []))
        .catch(() => {}),
    ];

    if (hasModule("ATTENDANCE")) {
      jobs.push(
        api
          .get("/company/time/ess/")
          .then((res) => setAttendance(res.data))
          .catch(() => {})
      );
    }
    if (hasModule("LEAVE")) {
      jobs.push(
        api
          .get("/company/leaves/ess/")
          .then((res) => setLeaves(res.data))
          .catch(() => {})
      );
    }
    if (hasModule("PAYROLL")) {
      jobs.push(
        api
          .get("/company/payroll/ess/")
          .then((res) => setPayroll(res.data))
          .catch(() => {})
      );
    }
    if (hasModule("CORE_HR")) {
      jobs.push(
        api
          .get("/company/enterprise/announcements/")
          .then((res) => setAnnouncements(res.data.results || []))
          .catch(() => {})
      );
    }

    await Promise.allSettled(jobs);
    setLoading(false);
  }, [hasModule]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handlePunch = async (action: "punch_in" | "punch_out") => {
    setPunchMsg("");
    setPunchErr("");
    try {
      await api.post("/company/time/ess/", { action, source: "Web" });
      setPunchMsg(action === "punch_in" ? "Checked in successfully." : "Checked out successfully.");
      await loadAll();
    } catch (err: any) {
      setPunchErr(err.response?.data?.error?.message || "Attendance punch failed.");
    }
  };

  if (loading) {
    return (
      <div className="text-center py-5">
        <div className="spinner-border text-primary" />
      </div>
    );
  }

  const emp = profile?.employee;
  const todayLog = attendance?.today;
  const totalAvailLeave = (leaves?.balances || []).reduce(
    (sum: number, b: any) => sum + (parseFloat(b.available) || 0),
    0
  );
  const pendingLeaves = (leaves?.requests || []).filter((r: any) => r.status === "Pending").length;
  const pendingOnboarding = (profile?.onboarding_tasks || []).filter((t: any) => !t.is_completed).length;
  const unreadNotifs = notifications.filter((n) => !n.is_read);
  const latestPayslip = (payroll?.payslips || [])[0] || null;
  const activeComp = payroll?.salary_structure || null;

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">
            Welcome, {emp?.full_name || user?.full_name}
          </h4>
          <p className="text-muted small mb-0">
            {tenant?.company_name}
            {emp ? ` · ${emp.employee_code} · ${emp.designation_title || "Employee"}${emp.department_name ? ` (${emp.department_name})` : ""}` : " · Employee Self-Service"}
          </p>
        </div>
        {emp && <StatusBadge status={emp.employment_status} />}
      </div>

      {punchMsg && <div className="alert alert-success py-2 small">{punchMsg}</div>}
      {punchErr && <div className="alert alert-danger py-2 small">{punchErr}</div>}

      {/* Top 4 Personal KPIs */}
      <div className="row g-3 mb-4">
        <div className="col-sm-6 col-xl-3">
          <StatCard
            title="Today's Attendance"
            value={
              !hasModule("ATTENDANCE")
                ? "Not Enabled"
                : todayLog?.check_out
                  ? `${todayLog.work_hours}h Done`
                  : todayLog?.check_in
                    ? "Checked In"
                    : "Not Checked In"
            }
            subtitle={
              todayLog?.check_in
                ? `In: ${new Date(todayLog.check_in).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`
                : "Mark today's check-in"
            }
            icon={<Clock size={20} />}
            accentClass="bg-primary-subtle text-primary"
          />
        </div>
        <div className="col-sm-6 col-xl-3">
          <StatCard
            title="Leave Balance"
            value={hasModule("LEAVE") ? `${totalAvailLeave.toFixed(1)}d` : "—"}
            subtitle={hasModule("LEAVE") ? `${pendingLeaves} pending leave request(s)` : "Leave module not enabled"}
            icon={<CalendarDays size={20} />}
            accentClass="bg-success-subtle text-success"
          />
        </div>
        <div className="col-sm-6 col-xl-3">
          <StatCard
            title={latestPayslip ? "Latest Net Payslip" : "Monthly Gross Fixed"}
            value={
              !hasModule("PAYROLL")
                ? "—"
                : latestPayslip
                  ? `₹${Number(latestPayslip.net_pay).toLocaleString("en-IN")}`
                  : activeComp
                    ? `₹${Number(activeComp.monthly_gross_fixed).toLocaleString("en-IN")}`
                    : "₹0"
            }
            subtitle={
              latestPayslip
                ? `For ${latestPayslip.month}/${latestPayslip.year}`
                : activeComp
                  ? `CTC ₹${Number(activeComp.ctc_annual).toLocaleString("en-IN")}/yr`
                  : "No payslip published yet"
            }
            icon={<IndianRupee size={20} />}
            accentClass="bg-info-subtle text-info-emphasis"
          />
        </div>
        <div className="col-sm-6 col-xl-3">
          <StatCard
            title="Notifications & Actions"
            value={unreadNotifs.length + pendingOnboarding + pendingLeaves}
            subtitle={`${unreadNotifs.length} unread alert(s) · ${pendingOnboarding} onboarding task(s)`}
            icon={<Bell size={20} />}
            accentClass="bg-warning-subtle text-warning-emphasis"
          />
        </div>
      </div>

      {/* Quick Punch Bar */}
      {hasModule("ATTENDANCE") && emp && (
        <div className="r2s-card p-3 mb-4 d-flex flex-wrap justify-content-between align-items-center gap-3">
          <div className="small">
            <strong>Quick Attendance Action:</strong>{" "}
            {todayLog?.check_in
              ? `Punched in at ${new Date(todayLog.check_in).toLocaleTimeString()}${todayLog.check_out ? ` · Punched out at ${new Date(todayLog.check_out).toLocaleTimeString()}` : ""}`
              : "You have not checked in yet today."}
          </div>
          <div className="d-flex gap-2">
            <button
              type="button"
              onClick={() => handlePunch("punch_in")}
              disabled={Boolean(todayLog?.check_in)}
              className="btn btn-sm btn-primary d-inline-flex align-items-center gap-1"
            >
              <LogIn size={14} /> Punch In
            </button>
            <button
              type="button"
              onClick={() => handlePunch("punch_out")}
              disabled={!todayLog?.check_in || Boolean(todayLog?.check_out)}
              className="btn btn-sm btn-outline-danger d-inline-flex align-items-center gap-1"
            >
              <LogOut size={14} /> Punch Out
            </button>
          </div>
        </div>
      )}

      <div className="row g-4">
        {/* Notifications & Announcements */}
        <div className="col-lg-7">
          <div className="r2s-card p-4 h-100">
            <div className="d-flex justify-content-between align-items-center mb-3">
              <h6 className="fw-bold mb-0 d-flex align-items-center gap-2">
                <Bell size={16} className="text-primary" /> Recent Notifications &amp; Announcements
              </h6>
              <Link to="/company/noticeboard" className="btn btn-link btn-sm p-0 text-decoration-none">
                View Noticeboard
              </Link>
            </div>

            {notifications.slice(0, 4).map((n) => (
              <div key={`n-${n.id}`} className="border-bottom py-2 small">
                <div className="d-flex justify-content-between">
                  <span className="fw-semibold">{n.title}</span>
                  <span className="text-muted" style={{ fontSize: "0.72rem" }}>
                    {n.is_read ? "Read" : "Unread"}
                  </span>
                </div>
                <div className="text-muted">{n.message}</div>
              </div>
            ))}

            {announcements.slice(0, 3).map((a) => (
              <div key={`a-${a.id}`} className="border-bottom py-2 small">
                <div className="d-flex justify-content-between align-items-center">
                  <span className="fw-semibold d-inline-flex align-items-center gap-1">
                    <Megaphone size={13} className="text-info" /> {a.title}
                  </span>
                  <StatusBadge status={a.priority === "Urgent" ? "Suspended" : a.priority === "Important" ? "Pending" : "Active"} />
                </div>
                <div className="text-muted">{a.content}</div>
              </div>
            ))}

            {notifications.length === 0 && announcements.length === 0 && (
              <div className="text-muted small py-3">No recent notifications or announcements.</div>
            )}
          </div>
        </div>

        {/* Pending Actions & ESS Quick Links */}
        <div className="col-lg-5">
          <div className="r2s-card p-4 h-100">
            <h6 className="fw-bold mb-3 d-flex align-items-center gap-2">
              <CheckCircle2 size={16} className="text-success" /> Quick Access (My ESS)
            </h6>
            <div className="d-grid gap-2">
              <Link to="/company/my-profile" className="btn btn-sm btn-outline-primary text-start d-flex align-items-center gap-2">
                <UserCheck size={15} /> My Profile, Employment Info &amp; Documents
              </Link>
              {hasModule("ATTENDANCE") && (
                <>
                  <Link to="/company/my-attendance" className="btn btn-sm btn-outline-primary text-start d-flex align-items-center gap-2">
                    <Clock size={15} /> My Attendance History &amp; Regularization
                  </Link>
                  <Link to="/company/my-timesheets" className="btn btn-sm btn-outline-primary text-start d-flex align-items-center gap-2">
                    <FileClock size={15} /> My Timesheets (Log Weekly Working Hours)
                  </Link>
                </>
              )}
              {hasModule("LEAVE") && (
                <Link to="/company/my-leaves" className="btn btn-sm btn-outline-primary text-start d-flex align-items-center gap-2">
                  <CalendarDays size={15} /> Apply Leave &amp; View Leave Balances
                </Link>
              )}
              {hasModule("PAYROLL") && (
                <Link to="/company/my-payslips" className="btn btn-sm btn-outline-primary text-start d-flex align-items-center gap-2">
                  <Receipt size={15} /> My Salary Structure, Payslips &amp; Tax
                </Link>
              )}
              <Link to="/company/my-requests" className="btn btn-sm btn-outline-primary text-start d-flex align-items-center gap-2">
                <FileText size={15} /> My Requests (HR Letters, Expenses, Loans, Exit)
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
