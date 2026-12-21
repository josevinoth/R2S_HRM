# Stage 1 & Proposed Storyboard — HRM SaaS Product Demonstration Video

**Prepared For:** R2 Tech Solutions  
**Configurable Brand Placeholder:** `[HR PRODUCT BRAND]` (default: **R2S** / **R2S HR**)  
**Target Specs:** `1920 × 1080` Full HD · 16:9 · 30 FPS · MP4 (H.264 + AAC) · Target Duration ~7.5–8.5 minutes  
**Voice-Over:** `en-GB-SoniaNeural` (British-International English Female, 115–130 WPM, natural pauses) via `edge-tts` (no paid API key required; optional Azure/ElevenLabs/OpenAI override via env var)  
**Source of Truth:** Live inspection of `c:\Users\BVM\antigravity_projects\R2S_HRM` (Zero modifications to business logic, schemas, or APIs)

---

## Stage 1 — Implemented-Module Inventory

### A. Verified Functional Modules Included in the Demonstration

| # | Spec Area | Implemented Status | Actual Verified Application Screens & Capabilities |
|---|---|---|---|
| **0** | **SaaS Entry & Control Plane** | **Implemented** | Public Home & 14-Day Trial Registration (`/`, `/register`), Login (`/login`), Super Admin Dashboard (`/saas/dashboard`), Customer Management (`/saas/customers`), GST Tax Invoice Print (`/saas/billing`). |
| **A** | **Company Dashboard** | **Implemented** | `/company/dashboard`: Active Users, Registered Employees vs Plan Limit, Branches count, Subscription Plan/Expiry card, and Recent Company Activity audit table. *(Note: BarCharts live on `/company/reports` and `/saas/dashboard`, not `/company/dashboard`.)* |
| **B** | **Organisation Management** | **Implemented** | `/company/organization`, `/company/org-chart`, `/company/profile`: Department & Designation CRUD with automatic `DEP_000X` / `DES_000X` codes, referential delete protection, interactive Org Chart reporting tree, Company Profile, Logo validation, Localization (Timezone/Currency/FY Start), and Branches view. |
| **C** | **Employee Management** | **Implemented** | `/company/employees`, `/company/employees/:id`: Searchable/filterable Employee Directory, Add Employee with country-code `<PhoneInput />`, Bulk CSV Import with template download, tabbed Employee Profile (Employment, Personal & Emergency, Statutory & Bank, Onboarding checklist, Documents & Lifecycle, Termination/Confirmation), and User Access tab (pull directory employee, Disable/Restore access). |
| **D** | **Recruitment & Onboarding** | **Implemented** | `/company/recruitment/jobs`, `/company/recruitment/tracking`, `/company/employees/:id`: Job Openings with `JO_10000+id` auto-codes & detailed Job Descriptions, Candidate Pipeline with Gender selection, Resume upload, Interview scheduling with Employee Directory panel selection, 1-click Convert-to-Employee, and 5-step Onboarding checklist + document uploads. |
| **E** | **Attendance & Shift Management** | **Implemented** | `/company/attendance`, `/company/shifts`, `/company/shift-roster`, `/company/holidays`, `/company/timesheets`: Web Punch-In/Out, Late arrival tracking, Attendance Regularization & HR/Manager approval, Weekly 7-day Shift Roster bulk assignment, Holidays management, Non-biometric Weekly Timesheets syncing to Attendance, and Attendance CSV export. |
| **F** | **Leave Management** | **Implemented** | `/company/leaves`: Configurable Leave Types & Quotas, Automatic Leave Balances, Employee Leave Application (half-day & weekday/holiday exclusion), Manager/HR Approval workflow updating attendance logs, Compensatory Off (Comp-Off) crediting, and Leave CSV export. |
| **G** | **Indian Payroll Management** | **Implemented** | `/company/payroll`, `/payroll/compensation`, `/payroll/loans`, `/payroll/statutory`, `/payroll/reports`: DB-driven Indian statutory rules (PF, ESI, PT, TDS, LWF, Gratuity, Bonus) with effective dates, CTC Compensation assignment, Old/New Tax Declarations, Employee Loans with automated Payroll EMI recovery, Monthly Payroll Run (`Process` → `Approve` → `Paid`), LOP integration, A4 Printable Payslip modal, Salary Register CSV, and PF/ESI/PT/TDS/LWF/Bank Advice CSV exports. |
| **H** | **Employee Self-Service (ESS)** | **Implemented** | `/company/my-profile`, `/company/my-payslips`, `/company/attendance`, `/company/leaves`, `/company/hr-letters`: Personal contact & onboarding status view, published Payslip viewing & PDF/Print modal, Punch-In/Out & Regularization, Leave balance & applications, HR Letter requests (Bonafide, Experience, Salary, Address Proof) with official printable letterhead. |
| **I** | **Performance Management** | **Implemented** | `/company/performance`: Appraisal Cycles creation, Employee KRA/KPI Goal assignment with weightages, Progress tracking (`0%–100%`), Self & Manager Review status workflow. |
| **J** | **Reports & Analytics** | **Implemented** | `/company/reports`: Interactive Recharts BarCharts for Headcount by Department and Monthly Payroll Trend (Gross vs Net), Expense Spend by Category, Recruitment Funnel breakdown, plus CSV exports across Attendance, Leaves, Salary Register, and Statutory reports. |
| **K** | **Administration, RBAC & Workflows** | **Implemented** | `/company/users`, `/company/roles`, `/company/workflows`, `/company/assets`, `/company/offboarding`, `/company/announcements`, `/company/training`, `/company/help`, `/company/settings`: Granular RBAC roles & custom role creation, Multi-level amount/department approval Workflows (`step_history`), IT Asset tracking blocking Offboarding F&F settlement until returned, Policy acknowledgements, LMS Training certificates, Support tickets, Dark/Light themes, Notification Bell, and Module Help Videos. |

---

### B. Excluded / Partially Implemented Items (Will NOT Be Invented or Shown)

1. **Multi-Round Separate Interview Session Objects & Automated Candidate Offer-Acceptance Email Link:** Currently `CandidateApplication` tracks a single scheduled interview and stage dropdown (`Offered`, `Hired`); multi-round scorecards and tokenized email Offer Accept/Decline links are **not** implemented yet.
2. **Form 16 PDF & Direct Bank NEFT Payout Integration:** Payroll computes TDS deductions and exports Bank Advice CSV, but Form 16 generation and live bank API transfers are not implemented.
3. **Biometric Hardware Push Daemon & Native Mobile Apps (iOS/Android):** Biometric device sync works only as an API/toggle foundation (with Web Punch & Timesheets active); separate React Native mobile apps are excluded per Phase 1 scope.
4. **Live Razorpay Automated Checkout:** Architecture stub exists behind credentials (`RAZORPAY_KEY_ID`); SaaS Billing currently records NEFT/offline payments and prints GST Tax Invoices.
5. **Interactive Company Dashboard Charts:** `/company/dashboard` shows KPI StatCards and Recent Activity (charts are demonstrated honestly inside `/company/reports`).

---

## Stage 2 — Proposed Video Storyboard (14 Scenes · ~8 Minutes)

> **Demo Environment Isolation:** Recorded at `1920 × 1080` against a dedicated isolated demo tenant (`Northstar Dynamics Pvt Ltd`, fictional employees such as *Ananya Nair*, *Kabir Mehta*, *Meera Krishnan*) created solely for recording and cleaned up immediately afterward. No `BVM Storage Solutions` or `TCS` records are touched. All passwords/tokens stay hidden.

| Scene | Section / Module | Target Duration | Visual Screen & Live Actions | Narration Theme (~115–130 WPM, British-Intl Female) |
|---|---|---|---|---|
| **01** | **Opening Brand Sequence** | 0:25 | Clean animated title card: **`[HR PRODUCT BRAND] HR`** — *"Human Resource Management Platform · A Smarter Way to Manage Your Workforce · A Product by R2 Tech Solutions"*, soft instrumental music fade-in. | Introduce `[HR PRODUCT BRAND]` from R2 Tech Solutions and the challenge of fragmented HR workflows. |
| **02** | **Platform Overview & Company Dashboard** | 0:35 | Public landing portal (`/`) transition to logged-in Company Dashboard (`/company/dashboard`), highlighting Active Users, Employee Capacity, Branches, Subscription Plan, Light/Dark theme, and Activity Audit table. | Introduce the multi-tenant workspace dashboard giving leadership instant operational visibility. |
| **03** | **Organisation Management** | 0:40 | `/company/organization` + `/company/org-chart` + `/company/profile`: Add Department (`Engineering`), Designation (`Senior Software Engineer`) showing automatic `DEP_` / `DES_` codes, inspect Company Profile/Branches, open interactive Org Chart. | Explain centralized organisation masters, automatic coding, referential integrity, and reporting hierarchy. |
| **04** | **Employee Management** | 0:45 | `/company/employees` + `/company/employees/:id`: Open Directory, create fictional employee *Kabir Mehta* with country-coded phone, open tabbed profile (Employment, Personal, Statutory/Bank masked PAN, Onboarding tasks, Documents upload). | Explain centralized employee master records, statutory/document storage, and faster HR administration. |
| **05** | **Recruitment & Onboarding** | 0:45 | `/company/recruitment/jobs` + `/company/recruitment/tracking`: Create Job Opening (`JO_1000X` auto-code + detailed JD), add candidate *Meera Krishnan* (Gender + Resume), schedule interview selecting Employee Directory panelists, click **Convert** to `Onboarding` employee + check onboarding checklist. | Show hire-to-onboard continuity from requisition and interview paneling to onboarding checklists without data re-entry. |
| **06** | **Attendance & Shift Management** | 0:45 | `/company/attendance`, `/company/shifts`, `/company/shift-roster`, `/company/timesheets`: Show Web Punch-In/Out & Regularization approval, Weekly 7-day Shift Roster bulk assignment, Holidays, and non-biometric Timesheet approval syncing to Attendance. | Explain real-time time tracking, flexible shift scheduling, regularization control, and non-biometric coverage. |
| **07** | **Leave Management** | 0:35 | `/company/leaves`: View Leave Types & Balances, submit leave application with holiday/weekend exclusion, approve request showing automatic Attendance & Balance update, plus Comp-Off credit workflow. | Highlight transparent leave balances, accurate holiday calculation, and streamlined manager approvals. |
| **08** | **Indian Payroll & Statutory Compliance** | 0:55 | `/company/payroll/statutory`, `/compensation`, `/loans`, `/payroll`, `/reports`: Show effective-dated PF/ESI/PT/TDS config, CTC compensation & Tax Declaration, Loan EMI setup, run monthly Payroll (`Process` → `Approve` → `Paid`), open A4 Printable Payslip & PF/ESI/Salary Register CSV preview. | Explain automated, configurable Indian payroll calculations, LOP & loan EMI recovery, and one-click payslips. |
| **09** | **Employee Self-Service (ESS) & HR Letters** | 0:35 | Switch to Employee view (`/company/my-profile`, `/my-payslips`, `/hr-letters`): Update personal phone/address, view published payslip modal, submit & preview official letterhead HR Bonafide letter. | Show how ESS empowers employees with self-service profile updates, payslips, and official HR letters. |
| **10** | **Performance Management** | 0:30 | `/company/performance`: Show Appraisal Cycle, assign weighted Goal (`25%`), update goal progress bar, and step through Self & Manager evaluation status. | Explain structured goal alignment and transparent appraisal progress tracking. |
| **11** | **Operations: Expenses, Assets, LMS & Offboarding** | 0:40 | Brief crisp tour across `/company/expenses` (claim & approval), `/company/assets` (IT laptop allocation), `/company/training` (LMS completion), and `/company/offboarding` (Asset return clearance enabling F&F settlement). | Highlight connected employee lifecycle governance from asset tracking & learning to clean F&F exit settlement. |
| **12** | **Reports & Analytics** | 0:30 | `/company/reports`: Highlight Department Headcount chart, Monthly Payroll Gross vs Net chart, Expense spend table, and Recruitment funnel summary. | Show how HR and leadership turn live PostgreSQL data into actionable workforce and cost insights. |
| **13** | **Administration, RBAC & Multi-Level Workflows** | 0:35 | `/company/roles`, `/company/users`, `/company/workflows`: Inspect granular RBAC permissions & Custom Role creation, User Access control, Notification Bell, and multi-stage Approval Workflow (`Manager → Finance`) with audit trail. | Emphasize enterprise governance, role-based access control, and configurable multi-level approvals. |
| **14** | **Closing Brand Sequence** | 0:25 | Clean closing card: **`[HR PRODUCT BRAND] HR`** · *"One Platform. Every People Process. Simplify HR. Empower People. Accelerate Growth. A Product by R2 Tech Solutions."* | Deliver the closing brand message inviting customers to build a better employee experience with R2 Tech Solutions. |

**Estimated Total Runtime:** ~8 minutes 15 seconds (6–10 minute target met cleanly).

---

## Folder Plan (`demo_video/`)

```text
demo_video/
|-- assets/         # Configurable brand cards, opening/closing animations, soft instrumental BGM
|-- audio/          # Scene-by-scene en-GB-SoniaNeural WAV/MP3 voice-over clips + mixed BGM track
|-- final/          # Final 1920x1080 30FPS H.264 MP4 product demonstration video
|-- recordings/     # Raw 1920x1080 Playwright browser screen captures per scene
|-- screenshots/    # High-res 1920x1080 key frame captures of every demonstrated module
|-- scripts/        # Complete narration script + Python/Playwright/FFmpeg build pipeline
|-- storyboard/     # Module inventory & scene-by-scene storyboard documents
|-- README.md       # Instructions to swap [HR PRODUCT BRAND], TTS provider, and regenerate MP4
```

## Voice & Tool Readiness Summary

- **Browser & Video Engine:** `Playwright` (`channel='msedge'`, `1920×1080`) + `FFmpeg` (`imageio-ffmpeg` `v9.0.2`) — verified installed in `backend\.venv`.
- **Voice-Over (`en-GB-SoniaNeural`):** British-International English Female neural voice via `edge-tts` — verified working with zero paid API keys required (`115–130 WPM`, configurable speaking rate). Optional paid TTS provider (Azure Speech / OpenAI / ElevenLabs) can be plugged in via environment variables in Stage 3 if desired.
- **Background Music:** Soft, warm corporate ambient instrumental bed synthesized locally in Python/FFmpeg (`-24 dB` ducked behind narration) so there are zero external copyright issues.
