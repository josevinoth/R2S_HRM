import React, { useEffect, useMemo, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import {
  ArrowRight,
  BarChart3,
  Briefcase,
  Building2,
  CalendarDays,
  CheckCircle2,
  Clock,
  GraduationCap,
  IndianRupee,
  Laptop,
  Lock,
  Mail,
  Receipt,
  ShieldCheck,
  Sparkles,
  Target,
  UserMinus,
  Users,
} from "lucide-react";
import api from "../../services/api";
import { useAuth } from "../../contexts/AuthContext";
import { PhoneInput } from "../../components/PhoneInput";
import r2sLogo from "../../assets/r2s-wordmark.svg";

interface DemoModuleOption {
  code: string;
  label: string;
  description: string;
  required?: boolean;
}

interface ModuleVisualStyle {
  accent: string;
  tint: string;
  border: string;
  category: "People & Time" | "Payroll & Finance" | "Talent & Growth";
  icon: React.ReactNode;
}

const MODULE_STYLES: Record<string, ModuleVisualStyle> = {
  CORE_HR: {
    accent: "#2563EB",
    tint: "rgba(37, 99, 235, 0.10)",
    border: "rgba(37, 99, 235, 0.35)",
    category: "People & Time",
    icon: <Users size={16} />,
  },
  ATTENDANCE: {
    accent: "#0D9488",
    tint: "rgba(13, 148, 136, 0.10)",
    border: "rgba(13, 148, 136, 0.35)",
    category: "People & Time",
    icon: <Clock size={16} />,
  },
  LEAVE: {
    accent: "#0284C7",
    tint: "rgba(2, 132, 199, 0.10)",
    border: "rgba(2, 132, 199, 0.35)",
    category: "People & Time",
    icon: <CalendarDays size={16} />,
  },
  PAYROLL: {
    accent: "#059669",
    tint: "rgba(5, 150, 105, 0.10)",
    border: "rgba(5, 150, 105, 0.35)",
    category: "Payroll & Finance",
    icon: <IndianRupee size={16} />,
  },
  RECRUITMENT: {
    accent: "#7C3AED",
    tint: "rgba(124, 58, 237, 0.10)",
    border: "rgba(124, 58, 237, 0.35)",
    category: "Talent & Growth",
    icon: <Briefcase size={16} />,
  },
  PERFORMANCE: {
    accent: "#4F46E5",
    tint: "rgba(79, 70, 229, 0.10)",
    border: "rgba(79, 70, 229, 0.35)",
    category: "Talent & Growth",
    icon: <Target size={16} />,
  },
  EXPENSES: {
    accent: "#D97706",
    tint: "rgba(217, 119, 6, 0.10)",
    border: "rgba(217, 119, 6, 0.35)",
    category: "Payroll & Finance",
    icon: <Receipt size={16} />,
  },
  ASSETS: {
    accent: "#0EA5E9",
    tint: "rgba(14, 165, 233, 0.10)",
    border: "rgba(14, 165, 233, 0.35)",
    category: "People & Time",
    icon: <Laptop size={16} />,
  },
  OFFBOARDING: {
    accent: "#E11D48",
    tint: "rgba(225, 29, 72, 0.09)",
    border: "rgba(225, 29, 72, 0.32)",
    category: "People & Time",
    icon: <UserMinus size={16} />,
  },
  LEARNING: {
    accent: "#9333EA",
    tint: "rgba(147, 51, 234, 0.10)",
    border: "rgba(147, 51, 234, 0.35)",
    category: "Talent & Growth",
    icon: <GraduationCap size={16} />,
  },
  REPORTS: {
    accent: "#0891B2",
    tint: "rgba(8, 145, 178, 0.10)",
    border: "rgba(8, 145, 178, 0.35)",
    category: "Payroll & Finance",
    icon: <BarChart3 size={16} />,
  },
};

const HERO_SPOTLIGHTS = [
  {
    key: "payroll",
    label: "Indian Payroll",
    color: "#059669",
    tint: "rgba(5, 150, 105, 0.12)",
    headline: "Zero-Error Indian Payroll, Statutory & Loans",
    summary: "Configurable PF, ESI, PT, TDS regimes, automated Loan EMI recovery, salary register CSVs & printable payslips.",
    metrics: ["PF / ESI / PT", "Old vs New TDS", "Loan EMI Auto-Deduct"],
  },
  {
    key: "time",
    label: "Attendance & Shifts",
    color: "#0D9488",
    tint: "rgba(13, 148, 136, 0.12)",
    headline: "Flexible Attendance, Shift Rosters & Timesheets",
    summary: "Web punch-in/out, 7-day weekly shift roster matrix, holiday calendars, regularization approvals & non-biometric timesheets.",
    metrics: ["7-Day Roster Grid", "Biometric / Timesheet", "CSV Exports"],
  },
  {
    key: "talent",
    label: "Hire to Retire",
    color: "#7C3AED",
    tint: "rgba(124, 58, 237, 0.12)",
    headline: "Recruitment, Onboarding, LMS & F&F Settlement",
    summary: "Convert candidates to employees in 1 click, issue printable HR letters, track IT assets & compute automated F&F payouts.",
    metrics: ["1-Click Hire", "IT Asset Gate", "Custom HR Letters"],
  },
  {
    key: "security",
    label: "SaaS Security",
    color: "#2563EB",
    tint: "rgba(37, 99, 235, 0.12)",
    headline: "Enterprise PostgreSQL RLS & Multi-Level Workflows",
    summary: "Shared database backed by row-level tenant isolation, custom RBAC roles, audit logs & multi-stage approval routing.",
    metrics: ["PostgreSQL RLS", "Granular RBAC", "Audit Redaction"],
  },
];

const FALLBACK_MODULES: DemoModuleOption[] = [
  { code: "CORE_HR", label: "Core HR & Employee Directory", description: "Employees, org chart, departments, documents, HR letters, workflows & ESS", required: true },
  { code: "ATTENDANCE", label: "Attendance, Shifts & Timesheets", description: "Web punch-in/out, shift roster, holidays, regularization & timesheets" },
  { code: "LEAVE", label: "Leave & Comp-Off Management", description: "Leave policies, balances, multi-level approval & comp-off credits" },
  { code: "PAYROLL", label: "Indian Payroll, Statutory & Loans", description: "CTC, PF/ESI/PT/TDS, payslips, salary register CSV & employee loan EMI" },
  { code: "RECRUITMENT", label: "Recruitment & Onboarding (ATS)", description: "Job postings, candidate resumes, interviews & convert-to-employee" },
  { code: "PERFORMANCE", label: "Performance & OKRs", description: "Appraisal cycles, KRA/KPI goals, self & manager evaluations" },
  { code: "EXPENSES", label: "Expenses & Reimbursements", description: "Expense claims, receipts & finance reimbursement workflows" },
  { code: "ASSETS", label: "Assets & IT Allocation", description: "Track laptops/assets & clearance holds during offboarding" },
  { code: "OFFBOARDING", label: "Offboarding & F&F Settlement", description: "Exit requests, clearances, gratuity & full-and-final settlement" },
  { code: "LEARNING", label: "Learning & Certifications (LMS)", description: "Mandatory courses, progress tracking & certificates" },
  { code: "REPORTS", label: "HR Analytics & Reports", description: "Headcount trends, retention analytics & executive dashboards" },
];

export const HomePage: React.FC = () => {
  const { user } = useAuth();
  const location = useLocation();
  const [modules, setModules] = useState<DemoModuleOption[]>(FALLBACK_MODULES);
  const [trialDays, setTrialDays] = useState(14);
  const [selectedModules, setSelectedModules] = useState<string[]>(["CORE_HR", "ATTENDANCE", "LEAVE"]);
  const [activeSpotlight, setActiveSpotlight] = useState(0);
  const [categoryFilter, setCategoryFilter] = useState<string>("All");
  const [trialPhase, setTrialPhase] = useState<0 | 1 | 2>(0);

  const [form, setForm] = useState({
    company_name: "",
    first_name: "",
    last_name: "",
    email: "",
    phone: "",
    employee_count: "150",
    password: "",
    confirm_password: "",
  });
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [successData, setSuccessData] = useState<{
    company_name: string;
    tenant_code: string;
    email: string;
    trial_end_date: string;
    enabled_modules: string[];
    login_url: string;
  } | null>(null);

  useEffect(() => {
    api
      .get("/auth/trial-options/")
      .then((res) => {
        if (res.data?.modules?.length) setModules(res.data.modules);
        if (res.data?.trial_days) setTrialDays(res.data.trial_days);
        if (res.data?.default_selected?.length) setSelectedModules(res.data.default_selected);
      })
      .catch(() => {
        // Fallback options already populated cleanly
      });
  }, []);

  useEffect(() => {
    if (location.pathname === "/register") {
      document.getElementById("register-trial")?.scrollIntoView({ behavior: "smooth" });
    }
  }, [location.pathname]);

  const completionPct = useMemo(() => {
    const checks = [
      Boolean(form.company_name.trim()),
      Boolean(form.first_name.trim()),
      Boolean(form.email.trim()),
      Boolean(form.phone.trim()),
      form.password.length >= 8,
      form.confirm_password.length >= 8 && form.password === form.confirm_password,
    ];
    return Math.round((checks.filter(Boolean).length / checks.length) * 100);
  }, [form]);

  const passwordStrength = useMemo(() => {
    const p = form.password;
    if (!p) return null;
    if (p.length >= 10 && /[A-Z]/.test(p) && /\d/.test(p) && /[^A-Za-z0-9]/.test(p)) {
      return { label: "Strong", color: "#059669", width: "100%" };
    }
    if (p.length >= 8) {
      return { label: "Good", color: "#2563EB", width: "68%" };
    }
    return { label: "Too short", color: "#D97706", width: "32%" };
  }, [form.password]);

  const toggleModule = (code: string, required?: boolean) => {
    if (required) return;
    setSelectedModules((prev) =>
      prev.includes(code) ? prev.filter((c) => c !== code) : [...prev, code]
    );
  };

  const applyPreset = (codes: string[]) => {
    setSelectedModules(codes);
  };

  const filteredModules = useMemo(() => {
    if (categoryFilter === "All") return modules;
    return modules.filter((m) => (MODULE_STYLES[m.code]?.category || "People & Time") === categoryFilter);
  }, [modules, categoryFilter]);

  const spotlight = HERO_SPOTLIGHTS[activeSpotlight];

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg("");

    if (form.password !== form.confirm_password) {
      setErrorMsg("Password and Confirm Password do not match.");
      return;
    }
    if (!form.phone.trim()) {
      setErrorMsg("Phone number with country code is required.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await api.post("/auth/register-trial/", {
        company_name: form.company_name.trim(),
        first_name: form.first_name.trim(),
        last_name: form.last_name.trim(),
        email: form.email.trim(),
        phone: form.phone.trim(),
        employee_count: Number(form.employee_count) || 50,
        password: form.password,
        confirm_password: form.confirm_password,
        selected_modules: selectedModules,
      });
      setSuccessData(res.data);
    } catch (err: any) {
      const apiErr = err.response?.data;
      const msg =
        apiErr?.error?.message ||
        apiErr?.company_name?.[0] ||
        apiErr?.email?.[0] ||
        apiErr?.password?.[0] ||
        apiErr?.confirm_password?.[0] ||
        "Unable to complete trial registration. Please check your details.";
      setErrorMsg(msg);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-vh-100 d-flex flex-column bg-white text-dark">
      {/* Styled Top Navbar */}
      <header className="sticky-top r2s-public-header" style={{ zIndex: 1030 }}>
        <div className="container py-2 py-md-3 d-flex align-items-center justify-content-between gap-3">
          <Link to="/" className="d-flex align-items-center gap-2 text-decoration-none">
            <div className="r2s-logo-pill shadow-sm" style={{ width: 54, height: 38 }}>
              <img
                src={r2sLogo}
                alt="R2S HRMS Cloud"
                style={{ width: "100%", height: "100%", objectFit: "contain", display: "block" }}
              />
            </div>
            <div>
              <span className="fw-bold d-block lh-1 text-white" style={{ fontSize: "1.06rem", letterSpacing: "0.01em" }}>
                R2S HRMS Cloud
              </span>
              <span className="d-block" style={{ fontSize: "0.72rem", color: "#3DD2CC", fontWeight: 500 }}>
                Enterprise Multi-Tenant SaaS
              </span>
            </div>
          </Link>

          <nav className="d-none d-md-flex align-items-center gap-1 small">
            <a href="#modules" className="r2s-public-navlink">
              HRMS Modules
            </a>
            <a href="#trial-flow" className="r2s-public-navlink">
              14-Day Trial Flow
            </a>
            <Link to="/login" className="r2s-public-navlink">
              Sign In
            </Link>
          </nav>

          <div className="d-flex align-items-center gap-2">
            {user ? (
              <Link
                to={user.is_super_admin ? "/saas/dashboard" : "/company/dashboard"}
                className="btn btn-sm px-3 py-2 fw-semibold d-inline-flex align-items-center gap-1 border-0"
                style={{ backgroundColor: "#3DD2CC", color: "#122D42", borderRadius: 10 }}
              >
                Open Workspace <ArrowRight size={15} />
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="btn btn-sm px-3 py-2 fw-medium d-none d-sm-inline-flex text-white"
                  style={{
                    border: "1px solid rgba(255, 255, 255, 0.28)",
                    backgroundColor: "rgba(255, 255, 255, 0.08)",
                    borderRadius: 10,
                  }}
                >
                  Sign In
                </Link>
                <a
                  href="#register-trial"
                  className="btn btn-sm px-3 py-2 fw-semibold d-inline-flex align-items-center gap-1 border-0 text-white shadow-sm"
                  style={{
                    background: "linear-gradient(90deg, #2563EB 0%, #0D9488 100%)",
                    borderRadius: 10,
                  }}
                >
                  Company Registration <ArrowRight size={15} />
                </a>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="r2s-hero-bg py-5 flex-grow-1">
        <div className="container py-lg-2">
          <div className="row g-4 g-lg-5 align-items-start">
            {/* Left Interactive Showcase Column */}
            <div className="col-lg-6 pt-lg-2">
              <div
                className="d-inline-flex align-items-center gap-2 px-3 py-1 rounded-pill mb-3 small fw-semibold"
                style={{
                  background: "linear-gradient(90deg, rgba(61,210,204,0.18), rgba(37,99,235,0.14))",
                  color: "#122D42",
                  border: "1px solid rgba(61,210,204,0.45)",
                }}
              >
                <Sparkles size={14} style={{ color: "#0D9488" }} />
                <span>MULTI-TENANT HR &amp; INDIAN PAYROLL CLOUD</span>
              </div>

              <h1
                className="fw-bold mb-3"
                style={{ color: "#122D42", fontSize: "clamp(2rem, 3.6vw, 2.95rem)", lineHeight: 1.15 }}
              >
                Cloud-Based{" "}
                <span
                  style={{
                    background: "linear-gradient(90deg, #2563EB 0%, #0D9488 55%, #6366F1 100%)",
                    WebkitBackgroundClip: "text",
                    WebkitTextFillColor: "transparent",
                  }}
                >
                  HR &amp; Payroll
                </span>{" "}
                Software in India
              </h1>

              <p className="fw-medium mb-3" style={{ color: "#334155", fontSize: "1.1rem" }}>
                Simplify HR, Attendance, Payroll &amp; Compliance in One Unified SaaS Platform
              </p>

              {/* Multi-Color Checkmark Highlights */}
              <ul className="list-unstyled d-grid gap-2 mb-4">
                {[
                  { text: "Keep employee data isolated with PostgreSQL Row-Level Security", color: "#2563EB" },
                  { text: "Run Indian payroll (PF, ESI, PT, TDS, Loans & Payslips) cleanly", color: "#059669" },
                  { text: "Automate attendance, shift rosters, timesheets & leave workflows", color: "#0D9488" },
                  { text: "Preview all 11 enterprise modules during your 14-day interactive demo", color: "#7C3AED" },
                ].map((item) => (
                  <li key={item.text} className="d-flex align-items-start gap-2">
                    <CheckCircle2 size={19} className="flex-shrink-0 mt-1" style={{ color: item.color }} />
                    <span className="text-secondary small">{item.text}</span>
                  </li>
                ))}
              </ul>

              {/* Interactive Multi-Color Feature Spotlight Switcher */}
              <div className="bg-white border rounded-4 p-3 p-md-4 shadow-sm mb-4">
                <div className="d-flex flex-wrap gap-2 mb-3">
                  {HERO_SPOTLIGHTS.map((sp, idx) => {
                    const isActive = idx === activeSpotlight;
                    return (
                      <button
                        key={sp.key}
                        type="button"
                        onClick={() => setActiveSpotlight(idx)}
                        className="btn btn-sm rounded-pill fw-semibold r2s-chip-interactive"
                        style={{
                          fontSize: "0.78rem",
                          padding: "0.3rem 0.8rem",
                          backgroundColor: isActive ? sp.color : sp.tint,
                          color: isActive ? "#ffffff" : sp.color,
                          border: `1px solid ${sp.color}40`,
                        }}
                      >
                        {sp.label}
                      </button>
                    );
                  })}
                </div>

                <h6 className="fw-bold mb-1" style={{ color: "#122D42" }}>
                  {spotlight.headline}
                </h6>
                <p className="text-secondary small mb-3">{spotlight.summary}</p>
                <div className="d-flex flex-wrap gap-2">
                  {spotlight.metrics.map((m) => (
                    <span
                      key={m}
                      className="badge rounded-pill px-3 py-2 fw-medium"
                      style={{
                        backgroundColor: spotlight.tint,
                        color: spotlight.color,
                        fontSize: "0.73rem",
                      }}
                    >
                      {m}
                    </span>
                  ))}
                </div>
              </div>

              <div className="d-flex flex-wrap align-items-center gap-3">
                <Link
                  to="/login"
                  className="btn btn-outline-primary px-4 py-2 fw-semibold d-inline-flex align-items-center gap-2"
                >
                  Existing Customer Sign In <ArrowRight size={16} />
                </Link>
                <a href="#modules" className="small fw-semibold text-decoration-none" style={{ color: "#122D42" }}>
                  Explore &amp; toggle all {modules.length} modules ↓
                </a>
              </div>
            </div>

            {/* Right Elevated Registration Card */}
            <div className="col-lg-6" id="register-trial">
              <div className="card border-0 shadow-lg overflow-hidden" style={{ borderRadius: 18 }}>
                <div className="r2s-gradient-bar" />
                {!successData ? (
                  <>
                    <div className="r2s-card-header-band px-4 py-3 d-flex justify-content-between align-items-center gap-2">
                      <div className="d-flex align-items-center gap-2">
                        <span
                          className="rounded-3 d-inline-flex align-items-center justify-content-center shadow-sm"
                          style={{
                            width: 36,
                            height: 36,
                            background: "linear-gradient(135deg, #122D42 0%, #2563EB 100%)",
                            color: "#3DD2CC",
                          }}
                        >
                          <Building2 size={18} />
                        </span>
                        <div>
                          <h3 className="fw-bold mb-0" style={{ color: "#122D42", fontSize: "1.22rem" }}>
                            Register Your Company
                          </h3>
                          <p className="text-muted mb-0" style={{ fontSize: "0.78rem" }}>
                            Start your {trialDays}-day live demo with chosen modules
                          </p>
                        </div>
                      </div>
                      <span
                        className="badge rounded-pill px-3 py-2 fw-semibold flex-shrink-0"
                        style={{ backgroundColor: "rgba(16, 185, 129, 0.16)", color: "#047857" }}
                      >
                        {trialDays}-Day Free Trial
                      </span>
                    </div>
                    <div className="card-body p-4 pt-3">

                      {/* Setup Progress Bar */}
                      <div className="my-3">
                        <div className="d-flex justify-content-between align-items-center mb-1" style={{ fontSize: "0.73rem" }}>
                          <span className="text-muted fw-medium">Workspace setup readiness</span>
                          <span className="fw-bold" style={{ color: completionPct === 100 ? "#059669" : "#2563EB" }}>
                            {completionPct}% · {selectedModules.length}/{modules.length} modules
                          </span>
                        </div>
                        <div className="progress" style={{ height: 6, borderRadius: 999 }}>
                          <div
                            className="progress-bar"
                            style={{
                              width: `${Math.max(completionPct, 8)}%`,
                              background: "linear-gradient(90deg, #3DD2CC 0%, #2563EB 60%, #10B981 100%)",
                              transition: "width 0.25s ease",
                            }}
                          />
                        </div>
                      </div>

                      {errorMsg && <div className="alert alert-danger py-2 small">{errorMsg}</div>}

                      <form onSubmit={handleSubmit}>
                        <div className="row g-2.5 g-3">
                          <div className="col-12">
                            <label className="form-label small fw-semibold mb-1">Company Name *</label>
                            <div className="input-group input-group-sm">
                              <span className="input-group-text bg-white">
                                <Building2 size={15} style={{ color: "#2563EB" }} />
                              </span>
                              <input
                                className="form-control"
                                required
                                placeholder="e.g., Acme Technologies Pvt Ltd"
                                value={form.company_name}
                                onChange={(e) => setForm({ ...form, company_name: e.target.value })}
                              />
                            </div>
                          </div>

                          <div className="col-md-6">
                            <label className="form-label small fw-semibold mb-1">First Name *</label>
                            <input
                              className="form-control form-control-sm"
                              required
                              placeholder="Your first name"
                              value={form.first_name}
                              onChange={(e) => setForm({ ...form, first_name: e.target.value })}
                            />
                          </div>

                          <div className="col-md-6">
                            <label className="form-label small fw-semibold mb-1">Last Name</label>
                            <input
                              className="form-control form-control-sm"
                              placeholder="Your last name"
                              value={form.last_name}
                              onChange={(e) => setForm({ ...form, last_name: e.target.value })}
                            />
                          </div>

                          <div className="col-12">
                            <label className="form-label small fw-semibold mb-1">Business Email *</label>
                            <div className="input-group input-group-sm">
                              <span className="input-group-text bg-white">
                                <Mail size={15} style={{ color: "#0D9488" }} />
                              </span>
                              <input
                                type="email"
                                className="form-control"
                                required
                                placeholder="name@company.com"
                                value={form.email}
                                onChange={(e) => setForm({ ...form, email: e.target.value })}
                              />
                            </div>
                          </div>

                          <div className="col-md-8">
                            <label className="form-label small fw-semibold mb-1">Country Code &amp; Phone *</label>
                            <PhoneInput
                              size="sm"
                              required
                              placeholder="98765 43210"
                              value={form.phone}
                              onChange={(v) => setForm({ ...form, phone: v })}
                            />
                          </div>

                          <div className="col-md-4">
                            <label className="form-label small fw-semibold mb-1">Employees *</label>
                            <input
                              type="number"
                              min={1}
                              max={50000}
                              required
                              className="form-control form-control-sm"
                              placeholder="150"
                              value={form.employee_count}
                              onChange={(e) => setForm({ ...form, employee_count: e.target.value })}
                            />
                          </div>

                          <div className="col-md-6">
                            <label className="form-label small fw-semibold mb-1">Password *</label>
                            <input
                              type="password"
                              required
                              minLength={8}
                              autoComplete="new-password"
                              className="form-control form-control-sm"
                              placeholder="Min 8 characters"
                              value={form.password}
                              onChange={(e) => setForm({ ...form, password: e.target.value })}
                            />
                            {passwordStrength && (
                              <div className="d-flex align-items-center gap-2 mt-1">
                                <div className="progress flex-grow-1" style={{ height: 4 }}>
                                  <div
                                    className="progress-bar"
                                    style={{ width: passwordStrength.width, backgroundColor: passwordStrength.color }}
                                  />
                                </div>
                                <span style={{ fontSize: "0.7rem", color: passwordStrength.color, fontWeight: 600 }}>
                                  {passwordStrength.label}
                                </span>
                              </div>
                            )}
                          </div>

                          <div className="col-md-6">
                            <label className="form-label small fw-semibold mb-1">Confirm Password *</label>
                            <input
                              type="password"
                              required
                              minLength={8}
                              autoComplete="new-password"
                              className="form-control form-control-sm"
                              placeholder="Re-enter password"
                              value={form.confirm_password}
                              onChange={(e) => setForm({ ...form, confirm_password: e.target.value })}
                            />
                          </div>

                          {/* Multi-Color Quick Presets + Interactive Module Pills */}
                          <div className="col-12">
                            <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
                              <label className="form-label small fw-semibold mb-0">
                                Modules for {trialDays}-Day Demo
                              </label>
                              <div className="d-flex flex-wrap gap-1">
                                <button
                                  type="button"
                                  className="btn btn-sm rounded-pill py-0 px-2 fw-medium"
                                  style={{ fontSize: "0.72rem", background: "rgba(37,99,235,0.1)", color: "#1d4ed8" }}
                                  onClick={() => applyPreset(["CORE_HR", "ATTENDANCE", "LEAVE"])}
                                >
                                  Starter (3)
                                </button>
                                <button
                                  type="button"
                                  className="btn btn-sm rounded-pill py-0 px-2 fw-medium"
                                  style={{ fontSize: "0.72rem", background: "rgba(5,150,105,0.12)", color: "#047857" }}
                                  onClick={() => applyPreset(["CORE_HR", "ATTENDANCE", "LEAVE", "PAYROLL", "REPORTS"])}
                                >
                                  HR + Payroll (5)
                                </button>
                                <button
                                  type="button"
                                  className="btn btn-sm rounded-pill py-0 px-2 fw-medium"
                                  style={{ fontSize: "0.72rem", background: "rgba(124,58,237,0.12)", color: "#6d28d9" }}
                                  onClick={() => applyPreset(modules.map((m) => m.code))}
                                >
                                  All ({modules.length})
                                </button>
                              </div>
                            </div>

                            <div className="d-flex flex-wrap gap-2">
                              {modules.map((m) => {
                                const active = selectedModules.includes(m.code);
                                const st = MODULE_STYLES[m.code] || MODULE_STYLES.CORE_HR;
                                return (
                                  <button
                                    key={m.code}
                                    type="button"
                                    onClick={() => toggleModule(m.code, m.required)}
                                    title={m.description}
                                    className="btn btn-sm rounded-pill d-inline-flex align-items-center gap-1 r2s-chip-interactive"
                                    style={{
                                      fontSize: "0.76rem",
                                      padding: "0.28rem 0.72rem",
                                      backgroundColor: active ? st.accent : "#f8fafc",
                                      color: active ? "#ffffff" : "#64748b",
                                      border: `1px solid ${active ? st.accent : "#cbd5e1"}`,
                                      fontWeight: active ? 600 : 500,
                                    }}
                                  >
                                    {active ? <CheckCircle2 size={12} /> : <Lock size={11} />}
                                    <span>{m.label.split(" & ")[0]}</span>
                                  </button>
                                );
                              })}
                            </div>
                            <div className="text-muted mt-1" style={{ fontSize: "0.72rem" }}>
                              Checked modules are unlocked immediately during trial; unchecked modules stay visible as disabled links in your sidebar.
                            </div>
                          </div>

                          <div className="col-12 mt-2">
                            <button
                              type="submit"
                              disabled={submitting}
                              className="btn w-100 py-2 fw-semibold text-white d-flex align-items-center justify-content-center gap-2 border-0 shadow-sm"
                              style={{
                                background: "linear-gradient(90deg, #2563EB 0%, #4F46E5 100%)",
                                borderRadius: 10,
                              }}
                            >
                              <span>{submitting ? "Creating Trial Workspace..." : "Start 14-Day Free Trial"}</span>
                              <ArrowRight size={16} />
                            </button>
                          </div>
                        </div>
                      </form>

                      <div className="text-center text-muted mt-3 d-flex align-items-center justify-content-center gap-1" style={{ fontSize: "0.75rem" }}>
                        <Lock size={13} style={{ color: "#059669" }} />
                        <span>Unique company &amp; email verified · Auto-denies access after {trialDays} days</span>
                      </div>
                    </div>
                  </>
                  ) : (
                    <div className="card-body p-4 text-center py-4">
                      <div className="d-inline-flex p-3 rounded-circle bg-success-subtle text-success mb-3">
                        <CheckCircle2 size={36} />
                      </div>
                      <h4 className="fw-bold mb-2" style={{ color: "#122D42" }}>
                        Trial Workspace Ready!
                      </h4>
                      <p className="text-secondary small mb-3">
                        Confirmation email with your login link has been sent to <strong>{successData.email}</strong>.
                      </p>

                      <div className="border rounded-3 p-3 text-start small bg-light mb-4">
                        <div className="mb-1">
                          <strong>Company:</strong> {successData.company_name} ({successData.tenant_code})
                        </div>
                        <div className="mb-1">
                          <strong>14-Day Trial Valid Until:</strong> {successData.trial_end_date}
                        </div>
                        <div className="d-flex flex-wrap gap-1 mt-2">
                          {successData.enabled_modules.map((code) => {
                            const st = MODULE_STYLES[code] || MODULE_STYLES.CORE_HR;
                            return (
                              <span
                                key={code}
                                className="badge rounded-pill"
                                style={{ backgroundColor: st.tint, color: st.accent }}
                              >
                                {code}
                              </span>
                            );
                          })}
                        </div>
                      </div>

                      <Link
                        to="/login"
                        className="btn btn-primary w-100 py-2 fw-semibold d-inline-flex align-items-center justify-content-center gap-2"
                      >
                        Go to Login Page <ArrowRight size={16} />
                      </Link>
                    </div>
                  )}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Interactive Trial Lifecycle Strip */}
      <section id="trial-flow" className="py-4 bg-white border-top">
        <div className="container">
          <div className="row g-3 align-items-center">
            {[
              {
                step: "Day 1 · Instant Onboarding",
                color: "#0D9488",
                tint: "rgba(13,148,136,0.1)",
                desc: "Register uniquely with company name & work email. Receive login link immediately and use selected modules.",
              },
              {
                step: "Days 1–14 · Live Module Preview",
                color: "#2563EB",
                tint: "rgba(37,99,235,0.1)",
                desc: "Explore registered modules hands-on while viewing locked links for the remaining enterprise modules in your sidebar.",
              },
              {
                step: "Day 15+ · Trial Expiry Gate",
                color: "#E11D48",
                tint: "rgba(225,29,72,0.09)",
                desc: "After 14 days, trial access denies cleanly across login & APIs until upgraded by Super Admin.",
              },
            ].map((item, idx) => (
              <div className="col-md-4" key={item.step}>
                <div
                  role="button"
                  onClick={() => setTrialPhase(idx as 0 | 1 | 2)}
                  className="p-3 rounded-4 h-100 r2s-chip-interactive"
                  style={{
                    backgroundColor: trialPhase === idx ? item.tint : "#f8fafc",
                    border: `1.5px solid ${trialPhase === idx ? item.color : "#e2e8f0"}`,
                    cursor: "pointer",
                  }}
                >
                  <div className="fw-bold small mb-1" style={{ color: item.color }}>
                    {item.step}
                  </div>
                  <div className="text-secondary" style={{ fontSize: "0.8rem" }}>
                    {item.desc}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Interactive Multi-Color Modules Explorer */}
      <section id="modules" className="py-5 bg-white border-top">
        <div className="container">
          <div className="d-flex flex-wrap justify-content-between align-items-end gap-3 mb-4">
            <div>
              <h2 className="fw-bold mb-1" style={{ color: "#122D42" }}>
                Complete Enterprise HRMS Suite
              </h2>
              <p className="text-muted small mb-0">
                Click any module card below to include or lock it in your 14-day demo registration above
              </p>
            </div>

            <div className="d-flex flex-wrap gap-2">
              {["All", "People & Time", "Payroll & Finance", "Talent & Growth"].map((cat) => (
                <button
                  key={cat}
                  type="button"
                  onClick={() => setCategoryFilter(cat)}
                  className={`btn btn-sm rounded-pill px-3 fw-medium ${
                    categoryFilter === cat ? "btn-dark" : "btn-outline-secondary"
                  }`}
                >
                  {cat}
                </button>
              ))}
            </div>
          </div>

          <div className="row g-3">
            {filteredModules.map((mod) => {
              const st = MODULE_STYLES[mod.code] || MODULE_STYLES.CORE_HR;
              const isSelected = selectedModules.includes(mod.code);
              return (
                <div className="col-md-6 col-lg-4" key={mod.code}>
                  <div
                    role="button"
                    onClick={() => toggleModule(mod.code, mod.required)}
                    className="r2s-module-card p-3 h-100 d-flex flex-column justify-content-between"
                    style={{
                      borderTop: `3px solid ${st.accent}`,
                      borderColor: isSelected ? st.accent : "#e2e8f0",
                      cursor: mod.required ? "default" : "pointer",
                    }}
                  >
                    <div>
                      <div className="d-flex justify-content-between align-items-center mb-2">
                        <div className="d-flex align-items-center gap-2">
                          <span
                            className="rounded-3 d-inline-flex align-items-center justify-content-center"
                            style={{ width: 32, height: 32, backgroundColor: st.tint, color: st.accent }}
                          >
                            {st.icon}
                          </span>
                          <h6 className="fw-bold mb-0 small" style={{ color: "#122D42" }}>
                            {mod.label}
                          </h6>
                        </div>
                        <span
                          className="badge rounded-pill"
                          style={{ backgroundColor: st.tint, color: st.accent, fontSize: "0.66rem" }}
                        >
                          {st.category}
                        </span>
                      </div>
                      <p className="text-muted small mb-3">{mod.description}</p>
                    </div>

                    <div className="d-flex justify-content-between align-items-center pt-2 border-top">
                      <span className="font-monospace text-muted" style={{ fontSize: "0.7rem" }}>
                        {mod.code}
                      </span>
                      <span
                        className="small fw-semibold d-inline-flex align-items-center gap-1"
                        style={{ color: isSelected ? st.accent : "#64748b", fontSize: "0.76rem" }}
                      >
                        {isSelected ? (
                          <>
                            <CheckCircle2 size={13} /> Included in Trial
                          </>
                        ) : (
                          <>
                            <Lock size={12} /> Click to Add to Trial
                          </>
                        )}
                      </span>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Security & Footer */}
      <footer id="security" className="py-4 border-top" style={{ backgroundColor: "#122D42", color: "#e2e8f0" }}>
        <div className="container d-flex flex-wrap justify-content-between align-items-center gap-3 small">
          <div className="d-flex align-items-center gap-2">
            <ShieldCheck size={16} style={{ color: "#3DD2CC" }} />
            <span>
              <strong style={{ color: "#3DD2CC" }}>R2S HRMS Cloud</strong> · Multi-Tenant SaaS with PostgreSQL RLS &amp; JWT Security
            </span>
          </div>
          <div className="d-flex gap-3">
            <a href="#register-trial" className="text-decoration-none text-light">
              14-Day Free Trial
            </a>
            <Link to="/login" className="text-decoration-none" style={{ color: "#3DD2CC" }}>
              Sign In
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
};
