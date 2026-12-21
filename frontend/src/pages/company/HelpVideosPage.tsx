import React, { useEffect, useState } from "react";
import { PlayCircle, Search, Video } from "lucide-react";

interface DemoVideoEntry {
  module_code: string;
  title: string;
  subtitle: string;
  status: "ready" | "pending";
  video_url?: string;
  updated_at?: string;
}

const DEFAULT_CATALOG: DemoVideoEntry[] = [
  { module_code: "ONBOARDING_TOUR", title: "Company Registration, Plans & Account Login", subtitle: "Starter/Growth/Enterprise Plans, 14-Day Trial Registration & Workspace Login", status: "pending" },
  { module_code: "CORE_HR", title: "Core HR & Employee Directory", subtitle: "Organisation Setup, Auto-Codes, Org Chart, Employee Master & Onboarding", status: "pending" },
  { module_code: "ATTENDANCE", title: "Attendance, Shifts & Timesheets", subtitle: "Web Punch-In/Out, Shift Roster Grid, Holidays, Regularization & Timesheets", status: "pending" },
  { module_code: "LEAVE", title: "Leave & Comp-Off Management", subtitle: "Leave Types, Balances, Holiday/Weekend Exclusion, Approvals & Comp-Off Credits", status: "pending" },
  { module_code: "PAYROLL", title: "Indian Payroll, Statutory & Loans", subtitle: "Effective-Dated PF/ESI/PT/TDS Rules, CTC, Loan EMI & A4 Payslips", status: "pending" },
  { module_code: "RECRUITMENT", title: "Recruitment & Onboarding", subtitle: "Job Openings (JO_10000+ID), Candidate Pipeline, Directory Panels & Conversion", status: "pending" },
  { module_code: "ESS", title: "Employee Self-Service & HR Letters", subtitle: "Personal Profile, Attendance, Leaves, Published Payslips & Official HR Letters", status: "pending" },
  { module_code: "PERFORMANCE", title: "Performance & OKRs", subtitle: "Appraisal Cycles, Weighted Employee Goals & Self/Manager Evaluations", status: "pending" },
  { module_code: "EXPENSES", title: "Expenses & Reimbursements", subtitle: "Travel & Expense Claims, Receipt Uploads & Finance Approvals", status: "pending" },
  { module_code: "ASSETS", title: "Assets & IT Allocation", subtitle: "IT Asset Inventory, Employee Assignment & Clearance Lifecycle", status: "pending" },
  { module_code: "OFFBOARDING", title: "Offboarding & F&F Settlement", subtitle: "Exit Workflow, Mandatory Asset Clearance Gate, Gratuity & F&F Settlement", status: "pending" },
  { module_code: "LEARNING", title: "Learning & Certifications (LMS)", subtitle: "Mandatory Training Courses, Progress Tracking & Automated Certificates", status: "pending" },
  { module_code: "REPORTS", title: "HR Analytics & Reports", subtitle: "Department Headcount Chart, Monthly Payroll Trend & Hiring Funnel", status: "pending" },
  { module_code: "ADMIN", title: "Company Admin, RBAC & Workflows", subtitle: "Company Dashboard, User Accounts, Granular Roles & Multi-Level Workflows", status: "pending" },
  { module_code: "FULL_TOUR", title: "Complete Product Walkthrough", subtitle: "Full end-to-end 1920x1080 product demonstration across all modules", status: "pending" },
];

export const HelpVideosPage: React.FC = () => {
  const [videos, setVideos] = useState<DemoVideoEntry[]>(DEFAULT_CATALOG);
  const [selectedCode, setSelectedCode] = useState<string>("CORE_HR");
  const [search, setSearch] = useState("");

  useEffect(() => {
    const basePrefix = import.meta.env.BASE_URL.replace(/\/+$/, "");
    fetch(`${basePrefix}/demo-videos/manifest.json?t=${Date.now()}`, { cache: "no-store" })
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (!data?.videos) return;
        const byCode: Record<string, DemoVideoEntry> = {};
        for (const v of data.videos) {
          const normalizedUrl =
            v.video_url && v.video_url.startsWith("/") && basePrefix && !v.video_url.startsWith(`${basePrefix}/`)
              ? `${basePrefix}${v.video_url}`
              : v.video_url;
          byCode[v.module_code] = { ...v, video_url: normalizedUrl };
        }
        const merged = DEFAULT_CATALOG.map((item) => byCode[item.module_code] || item);
        setVideos(merged);
        const firstReady = merged.find((m) => m.status === "ready");
        if (firstReady) setSelectedCode(firstReady.module_code);
      })
      .catch(() => {});
  }, []);

  const active = videos.find((v) => v.module_code === selectedCode) || videos[0];

  const filtered = videos.filter((v) => {
    const q = search.trim().toLowerCase();
    if (!q) return true;
    return (
      v.title.toLowerCase().includes(q) ||
      v.subtitle.toLowerCase().includes(q) ||
      v.module_code.toLowerCase().includes(q)
    );
  });

  const readyCount = videos.filter((v) => v.status === "ready").length;

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-3 mb-4">
        <div>
          <h4 className="fw-bold mb-1 d-flex align-items-center gap-2">
            <Video size={22} className="text-primary" /> Help &amp; Module Demo Videos
          </h4>
          <p className="text-muted small mb-0">
            Interactive product walkthroughs ({readyCount}/{videos.length} modules ready)
          </p>
        </div>

        <div className="input-group input-group-sm" style={{ maxWidth: 280 }}>
          <span className="input-group-text bg-white">
            <Search size={14} className="text-muted" />
          </span>
          <input
            className="form-control"
            placeholder="Filter modules..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
      </div>

      {/* Featured Video Player Card — Title on top, clean video below */}
      <div className="r2s-card p-4 mb-4">
        <div className="d-flex flex-wrap justify-content-between align-items-start gap-2 mb-3">
          <div>
            <div className="d-flex align-items-center gap-2 mb-1">
              <h5 className="fw-bold mb-0">{active.title}</h5>
              <span className="badge bg-primary-subtle text-primary">{active.module_code}</span>
              <span
                className={`badge ${
                  active.status === "ready" ? "bg-success-subtle text-success" : "bg-secondary-subtle text-secondary"
                }`}
              >
                {active.status === "ready" ? "Video Ready" : "Pending"}
              </span>
            </div>
            <p className="text-muted small mb-0">{active.subtitle}</p>
          </div>
        </div>

        {active.status === "ready" && active.video_url ? (
          <video
            key={active.video_url + (active.updated_at || "")}
            controls
            preload="metadata"
            className="w-100 rounded-3 border bg-dark shadow-sm"
            style={{ maxHeight: 540 }}
          >
            <source src={`${active.video_url}?v=${encodeURIComponent(active.updated_at || "1")}`} type="video/mp4" />
            Your browser does not support HTML5 video playback.
          </video>
        ) : (
          <div
            className="rounded-3 border d-flex flex-column align-items-center justify-content-center text-center p-5 bg-light"
            style={{ minHeight: 340 }}
          >
            <PlayCircle size={44} className="text-muted mb-2" />
            <h6 className="fw-bold mb-1">{active.title} — Demo Video Pending</h6>
            <p className="text-muted small mb-0" style={{ maxWidth: 420 }}>
              Select a module marked <strong>Ready</strong> below to watch its walkthrough.
            </p>
          </div>
        )}
      </div>

      {/* All Modules Grid */}
      <div className="row g-3">
        {filtered.map((item) => {
          const isSelected = item.module_code === active.module_code;
          return (
            <div className="col-md-6 col-lg-4" key={item.module_code}>
              <div
                role="button"
                onClick={() => setSelectedCode(item.module_code)}
                className={`r2s-card p-3 h-100 d-flex flex-column justify-content-between ${
                  isSelected ? "border-primary shadow-sm" : ""
                }`}
                style={{ cursor: "pointer", borderWidth: isSelected ? 2 : 1 }}
              >
                <div>
                  <div className="d-flex justify-content-between align-items-center mb-2">
                    <span className="badge bg-primary-subtle text-primary" style={{ fontSize: "0.68rem" }}>
                      {item.module_code}
                    </span>
                    <span
                      className={`badge ${
                        item.status === "ready" ? "bg-success-subtle text-success" : "bg-warning-subtle text-warning-emphasis"
                      }`}
                      style={{ fontSize: "0.68rem" }}
                    >
                      {item.status === "ready" ? "Ready" : "Pending"}
                    </span>
                  </div>
                  <h6 className="fw-bold small mb-1">{item.title}</h6>
                  <p className="text-muted mb-3" style={{ fontSize: "0.78rem" }}>
                    {item.subtitle}
                  </p>
                </div>

                <div className="d-flex justify-content-between align-items-center pt-2 border-top small">
                  <span className="text-primary fw-semibold d-inline-flex align-items-center gap-1">
                    <PlayCircle size={14} /> {item.status === "ready" ? "Watch Demo" : "Preview Details"}
                  </span>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
