import React, { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  Building2,
  CreditCard,
  FileText,
  HelpCircle,
  LayoutDashboard,
  LogOut,
  Menu,
  Receipt,
  Settings,
  Shield,
  Users,
  Layers,
  Clock,
  Pin,
  PinOff,
  CalendarDays,
  CalendarClock,
  IndianRupee,
  Sliders,
  FileSpreadsheet,
  Wallet,
  Briefcase,
  Target,
  Sun,
  Moon,
  Laptop,
  Lock,
  UserMinus,
  Megaphone,
  GraduationCap,
  FileClock,
  GitMerge,
  PlayCircle,
} from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { useTheme } from "../contexts/ThemeContext";
import { NotificationBell } from "../components/NotificationBell";
import r2sLogo from "../assets/r2s-wordmark.svg";

interface NavItem {
  label: string;
  to: string;
  icon: React.ReactNode;
  upcoming?: boolean;
  moduleCode?: string;
  anyPermissions?: string[];
  hideIfAnyPermissions?: string[];
}

interface NavGroup {
  title: string;
  moduleCode?: string;
  items: NavItem[];
}

const PRIVILEGED_WORKSPACE_PERMS = [
  "view_employee",
  "manage_users",
  "manage_company_settings",
  "view_payroll",
  "manage_attendance",
  "manage_leave",
  "approve_leave",
  "manage_recruitment",
  "manage_performance",
];

export const DashboardLayout: React.FC<{ mode: "superadmin" | "company" }> = ({ mode }) => {
  const { user, tenant, logout, hasModule, hasPermission } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);
  const [pinnedOpen, setPinnedOpen] = useState<boolean>(() => {
    return localStorage.getItem("r2s_sidebar_pinned") === "true";
  });
  const [isHovered, setIsHovered] = useState(false);

  const collapsed = !pinnedOpen && !isHovered && !sidebarOpen;

  const togglePinned = () => {
    setPinnedOpen((prev) => {
      const next = !prev;
      localStorage.setItem("r2s_sidebar_pinned", String(next));
      return next;
    });
  };

  const superAdminGroups: NavGroup[] = [
    {
      title: "Control Plane",
      items: [
        { label: "Dashboard", to: "/saas/dashboard", icon: <LayoutDashboard size={18} /> },
        { label: "Customer Companies", to: "/saas/customers", icon: <Building2 size={18} /> },
        { label: "Subscription Plans", to: "/saas/plans", icon: <Layers size={18} /> },
        { label: "Subscriptions", to: "/saas/subscriptions", icon: <CreditCard size={18} /> },
        { label: "Billing", to: "/saas/billing", icon: <Receipt size={18} /> },
      ],
    },
    {
      title: "Platform Governance",
      items: [
        { label: "User Management", to: "/saas/users", icon: <Users size={18} /> },
        { label: "System Health", to: "/saas/system-health", icon: <Activity size={18} /> },
        { label: "Audit Logs", to: "/saas/audit-logs", icon: <FileText size={18} /> },
        { label: "Support Management", to: "/saas/support", icon: <HelpCircle size={18} /> },
        { label: "Platform Settings", to: "/saas/settings", icon: <Settings size={18} /> },
      ],
    },
  ];

  const companyGroups: NavGroup[] = [
    {
      title: "Workspace",
      items: [
        {
          label: "Dashboard & Reports",
          to: "/company/dashboard",
          icon: <LayoutDashboard size={18} />,
          anyPermissions: PRIVILEGED_WORKSPACE_PERMS,
        },
      ],
    },
    {
      title: "My ESS",
      items: [
        {
          label: "My Dashboard",
          to: "/company/dashboard",
          icon: <LayoutDashboard size={18} />,
          hideIfAnyPermissions: PRIVILEGED_WORKSPACE_PERMS,
        },
        {
          label: "My Dashboard (ESS)",
          to: "/company/my-dashboard",
          icon: <LayoutDashboard size={18} />,
          anyPermissions: PRIVILEGED_WORKSPACE_PERMS,
        },
        { label: "My Profile & Docs", to: "/company/my-profile", icon: <Shield size={18} />, moduleCode: "CORE_HR" },
        { label: "My Attendance", to: "/company/my-attendance", icon: <Clock size={18} />, moduleCode: "ATTENDANCE" },
        { label: "My Timesheets", to: "/company/my-timesheets", icon: <FileClock size={18} />, moduleCode: "ATTENDANCE" },
        { label: "Holidays", to: "/company/holidays", icon: <CalendarDays size={18} />, moduleCode: "ATTENDANCE", hideIfAnyPermissions: ["manage_attendance"] },
        { label: "My Leave", to: "/company/my-leaves", icon: <CalendarDays size={18} />, moduleCode: "LEAVE" },
        { label: "My Payslips & Salary", to: "/company/my-payslips", icon: <Receipt size={18} />, moduleCode: "PAYROLL" },
        { label: "My Requests", to: "/company/my-requests", icon: <FileText size={18} /> },
        { label: "My Assigned Assets", to: "/company/my-assets", icon: <Laptop size={18} />, moduleCode: "ASSETS", hideIfAnyPermissions: ["edit_employee", "delete_employee", "view_employee"] },
        { label: "My Goals & Reviews", to: "/company/my-performance", icon: <Target size={18} />, moduleCode: "PERFORMANCE", hideIfAnyPermissions: ["manage_performance"] },
        { label: "My Training & Certs", to: "/company/my-training", icon: <GraduationCap size={18} />, moduleCode: "LEARNING", hideIfAnyPermissions: ["manage_company_settings", "edit_employee"] },
        { label: "Noticeboard & Policies", to: "/company/noticeboard", icon: <Megaphone size={18} />, moduleCode: "CORE_HR", hideIfAnyPermissions: ["manage_company_settings"] },
        { label: "My Team", to: "/company/my-team", icon: <Users size={18} />, moduleCode: "CORE_HR", anyPermissions: ["approve_leave", "manage_attendance"] },
      ],
    },
    {
      title: "Core HR",
      moduleCode: "CORE_HR",
      items: [
        { label: "Employee Directory", to: "/company/employees", icon: <Users size={18} />, anyPermissions: ["view_employee"] },
        { label: "Org Chart", to: "/company/org-chart", icon: <Layers size={18} />, anyPermissions: ["view_employee"] },
        { label: "Departments & Roles", to: "/company/organization", icon: <Building2 size={18} />, anyPermissions: ["manage_company_settings"] },
        { label: "Announcements & Policies", to: "/company/announcements", icon: <Megaphone size={18} />, anyPermissions: ["manage_company_settings"] },
        { label: "HR Letters & Issuance", to: "/company/hr-letters", icon: <FileText size={18} />, anyPermissions: ["edit_employee"] },
        {
          label: "Workflows & Approvals",
          to: "/company/workflows",
          icon: <GitMerge size={18} />,
          anyPermissions: ["manage_company_settings", "approve_leave", "approve_payroll", "manage_attendance"],
        },
      ],
    },
    {
      title: "Attendance",
      moduleCode: "ATTENDANCE",
      items: [
        { label: "Attendance", to: "/company/attendance", icon: <Clock size={18} />, anyPermissions: ["manage_attendance", "approve_leave"] },
        { label: "Timesheets", to: "/company/timesheets", icon: <FileClock size={18} />, anyPermissions: ["manage_attendance", "approve_leave"] },
        { label: "Shifts", to: "/company/shifts", icon: <CalendarClock size={18} />, anyPermissions: ["manage_attendance"] },
        { label: "Shift Roster", to: "/company/shift-roster", icon: <CalendarDays size={18} />, anyPermissions: ["manage_attendance"] },
        { label: "Holidays", to: "/company/holidays", icon: <CalendarDays size={18} />, anyPermissions: ["manage_attendance"] },
      ],
    },
    {
      title: "Leave",
      moduleCode: "LEAVE",
      items: [
        { label: "Leave Management", to: "/company/leaves", icon: <CalendarDays size={18} />, anyPermissions: ["manage_leave", "approve_leave"] },
      ],
    },
    {
      title: "Payroll",
      moduleCode: "PAYROLL",
      items: [
        { label: "Payroll Runs", to: "/company/payroll", icon: <IndianRupee size={18} />, anyPermissions: ["view_payroll", "process_payroll", "approve_payroll"] },
        { label: "Salary & CTC", to: "/company/payroll/compensation", icon: <Wallet size={18} />, anyPermissions: ["view_payroll", "process_payroll"] },
        { label: "Loans & Advances", to: "/company/payroll/loans", icon: <IndianRupee size={18} />, anyPermissions: ["view_payroll", "process_payroll", "approve_payroll"] },
        { label: "Statutory Rules", to: "/company/payroll/statutory", icon: <Sliders size={18} />, anyPermissions: ["view_payroll", "process_payroll"] },
        { label: "Statutory Reports", to: "/company/payroll/reports", icon: <FileSpreadsheet size={18} />, anyPermissions: ["view_payroll"] },
      ],
    },
    {
      title: "Recruitment",
      moduleCode: "RECRUITMENT",
      items: [
        { label: "Job Openings", to: "/company/recruitment/jobs", icon: <Briefcase size={18} />, anyPermissions: ["manage_recruitment"] },
        { label: "Applicant Tracking", to: "/company/recruitment/tracking", icon: <Users size={18} />, anyPermissions: ["manage_recruitment"] },
      ],
    },
    {
      title: "Performance",
      moduleCode: "PERFORMANCE",
      items: [
        { label: "Performance & OKRs", to: "/company/performance", icon: <Target size={18} />, anyPermissions: ["manage_performance"] },
      ],
    },
    {
      title: "Expenses",
      moduleCode: "EXPENSES",
      items: [
        { label: "Expenses", to: "/company/expenses", icon: <Receipt size={18} />, anyPermissions: ["approve_payroll", "view_payroll"] },
      ],
    },
    {
      title: "Assets & IT",
      moduleCode: "ASSETS",
      items: [
        { label: "Assets & IT", to: "/company/assets", icon: <Laptop size={18} />, anyPermissions: ["edit_employee", "delete_employee", "view_employee"] },
      ],
    },
    {
      title: "Offboarding",
      moduleCode: "OFFBOARDING",
      items: [
        { label: "Exit & F&F", to: "/company/offboarding", icon: <UserMinus size={18} />, anyPermissions: ["edit_employee", "approve_payroll"] },
      ],
    },
    {
      title: "Learning (LMS)",
      moduleCode: "LEARNING",
      items: [
        { label: "Training & Certs", to: "/company/training", icon: <GraduationCap size={18} />, anyPermissions: ["manage_company_settings", "edit_employee"] },
      ],
    },
    {
      title: "Administration",
      items: [
        { label: "Company Profile", to: "/company/profile", icon: <Building2 size={18} />, anyPermissions: ["manage_company_settings"] },
        { label: "User Management", to: "/company/users", icon: <Users size={18} />, anyPermissions: ["manage_users"] },
        { label: "Role Management", to: "/company/roles", icon: <Shield size={18} />, anyPermissions: ["manage_users"] },
        { label: "Subscription Details", to: "/company/subscription", icon: <CreditCard size={18} />, anyPermissions: ["manage_company_settings"] },
        { label: "Support", to: "/company/support", icon: <HelpCircle size={18} />, anyPermissions: ["manage_company_settings", "manage_users"] },
        { label: "Account Settings", to: "/company/settings", icon: <Settings size={18} /> },
      ],
    },
    {
      title: "Help & Learning",
      items: [
        { label: "Module Demo Videos", to: "/company/help", icon: <PlayCircle size={18} /> },
      ],
    },
  ];

  const navGroups =
    mode === "superadmin"
      ? superAdminGroups
      : companyGroups;

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <div className="r2s-shell">
      {sidebarOpen && (
        <div
          className="position-fixed top-0 start-0 w-100 h-100 bg-dark bg-opacity-50 d-lg-none"
          style={{ zIndex: 1040 }}
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside
        className={`r2s-sidebar ${sidebarOpen ? "open" : ""} ${collapsed ? "collapsed" : ""}`}
        onMouseEnter={() => setIsHovered(true)}
        onMouseLeave={() => setIsHovered(false)}
      >
        <div className="r2s-sidebar-brand">
          <div className="d-flex align-items-center gap-2 overflow-hidden">
            <div className="r2s-logo-pill">
              <img
                src={r2sLogo}
                alt="R2S HRMS Cloud"
                style={{ width: "100%", height: "100%", objectFit: "contain", display: "block" }}
              />
            </div>
            {!collapsed && (
              <div className="text-truncate" style={{ minWidth: 0 }}>
                <div className="fw-bold text-white lh-sm" style={{ fontSize: "0.95rem" }}>R2S HRMS Cloud</div>
                <div className="small text-secondary text-truncate" style={{ fontSize: "0.73rem" }}>
                  {mode === "superadmin" ? "SaaS Control Plane" : tenant?.company_name || "Company Portal"}
                </div>
              </div>
            )}
          </div>
          {!collapsed && (
            <button
              type="button"
              onClick={togglePinned}
              className="r2s-collapse-btn d-none d-lg-inline-flex"
              title={pinnedOpen ? "Unpin (collapse on leave)" : "Pin sidebar open"}
              aria-label={pinnedOpen ? "Unpin sidebar" : "Pin sidebar open"}
            >
              {pinnedOpen ? <PinOff size={15} /> : <Pin size={15} />}
            </button>
          )}
        </div>

        <nav className="py-2 flex-grow-1 overflow-auto">
          {navGroups.map((group, gIdx) => {
            const groupEnabled = mode === "superadmin" || hasModule(group.moduleCode);
            const visibleItems =
              mode === "superadmin"
                ? group.items
                : group.items.filter((item) => {
                    if (
                      item.anyPermissions &&
                      item.anyPermissions.length > 0 &&
                      !item.anyPermissions.some((p) => hasPermission(p))
                    ) {
                      return false;
                    }
                    if (
                      item.hideIfAnyPermissions &&
                      item.hideIfAnyPermissions.length > 0 &&
                      item.hideIfAnyPermissions.some((p) => hasPermission(p))
                    ) {
                      return false;
                    }
                    return true;
                  });
            if (visibleItems.length === 0) return null;
            return (
              <div key={group.title} className={gIdx > 0 ? "mt-2 pt-2 border-top border-white border-opacity-10" : ""}>
                {!collapsed && (
                  <div className="r2s-nav-group-label">
                    <span>{group.title}</span>
                    {group.moduleCode && (
                      <span className={`r2s-module-tag ${groupEnabled ? "" : "locked"}`}>
                        {groupEnabled ? group.moduleCode : "LOCKED"}
                      </span>
                    )}
                  </div>
                )}
                {visibleItems.map((item) => {
                  const itemEnabled = groupEnabled && (mode === "superadmin" || hasModule(item.moduleCode));
                  return itemEnabled ? (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      title={collapsed ? `${item.label} (${group.title})` : undefined}
                      onClick={() => setSidebarOpen(false)}
                      className={({ isActive }) => `r2s-nav-link ${isActive ? "active" : ""}`}
                    >
                      <span className="d-inline-flex flex-shrink-0">{item.icon}</span>
                      {!collapsed && (
                        <>
                          <span className="flex-grow-1 text-truncate">{item.label}</span>
                          {item.upcoming && (
                            <span className="badge bg-secondary bg-opacity-50 text-light" style={{ fontSize: "0.65rem" }}>
                              Soon
                            </span>
                          )}
                        </>
                      )}
                    </NavLink>
                  ) : (
                    <div
                      key={item.to}
                      aria-disabled="true"
                      title={`${item.label} — Not enabled in your active plan/demo`}
                      className="r2s-nav-link r2s-nav-disabled"
                    >
                      <span className="d-inline-flex flex-shrink-0">{item.icon}</span>
                      {!collapsed && (
                        <>
                          <span className="flex-grow-1 text-truncate">{item.label}</span>
                          <Lock size={12} className="flex-shrink-0 opacity-75" />
                        </>
                      )}
                    </div>
                  );
                })}
              </div>
            );
          })}
        </nav>

        <div className="p-3 border-top border-secondary border-opacity-25">
          <button
            onClick={handleLogout}
            title={collapsed ? "Sign Out" : undefined}
            className="btn btn-sm w-100 d-flex align-items-center justify-content-center gap-2 r2s-signout-btn"
          >
            <LogOut size={16} />
            {!collapsed && <span>Sign Out</span>}
          </button>
        </div>
      </aside>

      <div className="r2s-main">
        <header className="r2s-topbar">
          <div className="d-flex align-items-center gap-3">
            <button
              className="btn btn-outline-light btn-sm d-lg-none"
              onClick={() => setSidebarOpen(true)}
              aria-label="Toggle Menu"
            >
              <Menu size={20} />
            </button>
            <span className="fw-semibold text-white d-none d-sm-inline" style={{ fontSize: "0.95rem" }}>
              {mode === "superadmin"
                ? "Platform Administration"
                : tenant?.company_name || "Company"}
            </span>
            {mode === "company" && tenant?.is_trial && tenant.trial_end_date && (
              <span
                className="badge rounded-pill d-none d-md-inline-flex align-items-center"
                style={{ backgroundColor: "rgba(61, 210, 204, 0.2)", color: "#3DD2CC", fontSize: "0.73rem" }}
              >
                14-Day Trial · Ends {tenant.trial_end_date}
              </span>
            )}
          </div>

          <div className="d-flex align-items-center gap-3">
            <NotificationBell mode={mode} />
            <button
              type="button"
              onClick={toggleTheme}
              className="r2s-theme-toggle"
              title={`Switch to ${theme === "light" ? "Dark" : "Light"} Mode`}
              aria-label="Toggle color theme"
            >
              {theme === "light" ? <Moon size={15} /> : <Sun size={15} />}
              <span className="d-none d-md-inline">{theme === "light" ? "Dark" : "Light"}</span>
            </button>
            <div className="text-end d-none d-sm-block">
              <div className="small fw-semibold text-white">{user?.full_name}</div>
              <div style={{ fontSize: "0.75rem", color: "#cbd5e1" }}>
                {user?.email}
              </div>
            </div>
            <div
              className="rounded-circle fw-bold d-flex align-items-center justify-content-center shadow-sm"
              style={{
                width: 36,
                height: 36,
                backgroundColor: "#3DD2CC",
                color: "#122D42",
              }}
            >
              {user?.first_name?.[0]?.toUpperCase() || "U"}
            </div>
            <button
              type="button"
              onClick={handleLogout}
              className="btn btn-sm btn-outline-light d-inline-flex align-items-center gap-1"
              title="Logout"
              aria-label="Logout"
            >
              <LogOut size={15} />
              <span className="d-none d-md-inline">Logout</span>
            </button>
          </div>
        </header>

        <main className="r2s-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
