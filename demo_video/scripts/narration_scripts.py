"""
Complete configurable narration scripts and scene definitions for the
R2 Tech Solutions HRM SaaS Product Demonstration Video.

Environment Variables:
  HR_PRODUCT_BRAND      Brand display name (default: "R2S")
  HR_PRODUCT_TTS_NAME   Spoken brand pronunciation (default: "R two S")
  HR_TTS_VOICE          edge-tts voice (default: "en-GB-SoniaNeural")
  HR_TTS_RATE           Speaking rate adjustment (default: "-14%" for ~120 WPM)
"""

import os
from pathlib import Path

BRAND_NAME = os.environ.get("HR_PRODUCT_BRAND", "R2S")
BRAND_SPOKEN = os.environ.get("HR_PRODUCT_TTS_NAME", "R two S")


def get_scenes():
    b = BRAND_NAME
    bs = BRAND_SPOKEN
    return [
        {
            "id": "01",
            "slug": "opening_brand",
            "module": "Opening Introduction",
            "route": "/",
            "caption_title": f"{b} HR — Human Resource Management Platform",
            "caption_text": "A Smarter Way to Manage Your Workforce · A Product by R2 Tech Solutions",
            "narration": (
                f"Welcome to {bs} H R, an intelligent Human Resource Management platform from R two Tech Solutions. "
                "Managing employees, attendance, leave, payroll, and daily H R operations can quickly become complex for growing organisations. "
                "Our platform brings essential human resource processes together in one integrated cloud system, helping businesses simplify administration, improve visibility, and deliver a better employee experience. "
                "Let us explore the platform and its key capabilities step by step."
            ),
        },
        {
            "id": "02",
            "slug": "company_dashboard",
            "module": "A. Dashboard & Reports",
            "route": "/company/dashboard",
            "caption_title": "Dashboard & Reports — Executive Overview",
            "caption_text": "8 live KPIs, global date & department filters, light/dark themes & Business Intelligence",
            "narration": (
                f"After signing in, company leaders land directly on the {bs} Dashboard and Reports workspace. "
                "Instead of static numbers, eight executive key performance indicators pull live from PostgreSQL, covering active employees, daily attendance, leave coverage, new joiners, attrition rate, and monthly gross payroll. "
                "A global filter bar lets managers slice data by period, department, branch, and employment type, while users can switch between light and dark themes from the top bar. "
                "Now let us set up the organisation structure."
            ),
        },
        {
            "id": "03",
            "slug": "organisation_management",
            "module": "B. Organisation Management",
            "route": "/company/organization",
            "caption_title": "Organisation Management & Org Chart",
            "caption_text": "Company profile, branches, automatic department & designation codes, and live reporting hierarchy",
            "narration": (
                "Let us explore the Organisation Management module. "
                "This section maintains your company profile, regional localization, branches, departments, and job designations in one consistent structure. "
                "When an administrator creates a new department or designation, the platform generates structured reference codes automatically and protects linked employee records from accidental deletion. "
                "By opening the interactive Organisation Chart, managers can immediately visualise reporting lines across every department. "
                "With the foundation ready, let us move into Employee Management."
            ),
        },
        {
            "id": "04",
            "slug": "employee_management",
            "module": "C. Employee Management",
            "route": "/company/employees",
            "caption_title": "Employee Master & Profiles",
            "caption_text": "Employee directory, bulk CSV import, personal/statutory tabs, document repository & user access linking",
            "narration": (
                "Next is the Employee Management module, which provides a centralised directory for all workforce records. "
                "H R teams can search employees, filter by department or status, import bulk spreadsheets, or add a new employee directly with employment details and contact information. "
                "Opening an employee profile organises employment history, personal contacts, statutory and bank identifiers with masked tax fields, onboarding checklists, and uploaded documents under clear tabs. "
                "From one unified screen, H R administrators reduce manual paperwork and access verified records whenever needed. "
                "Let us see how new talent enters this directory through Recruitment and Onboarding."
            ),
        },
        {
            "id": "05",
            "slug": "recruitment_onboarding",
            "module": "D. Recruitment & Onboarding",
            "route": "/company/recruitment/jobs",
            "caption_title": "Recruitment, Offers & Onboarding",
            "caption_text": "Job openings (JO_10000+ID), directory interview panels, role salary bands, offer acceptance links & HR onboarding",
            "narration": (
                "The Recruitment module divides hiring cleanly into Job Openings and Applicant Tracking. "
                "H R teams publish job openings with automated requisition codes, department links, and detailed role descriptions. "
                "Inside Applicant Tracking, recruiters capture candidate profiles with resumes and schedule interviews using panelists from the employee directory. "
                "When ready to hire, H R maintains role-wise salary compensation templates that automatically pre-fill offer packages, while allowing flexible adjustments for deserving candidates. "
                "Releasing an offer emails a secure acceptance link directly to the candidate. Once accepted, H R is notified immediately to onboard the hire with their finalised salary structure in one click. "
                "Let us now look at daily Attendance and Shift Management."
            ),
        },
        {
            "id": "06",
            "slug": "attendance_shifts",
            "module": "E. Attendance & Shift Management",
            "route": "/company/attendance",
            "caption_title": "Attendance, Shifts & Timesheets",
            "caption_text": "Web punch-in/out, regularization approvals, weekly shift roster grid, holidays & timesheets",
            "narration": (
                "Let us explore Attendance and Shift Management. "
                "This module tracks daily check-in and check-out punches, late arrivals, and work hours across the organisation. "
                "Employees can submit attendance regularisation requests for missed punches, which managers review and approve in seconds. "
                "For structured scheduling, administrators define work shifts and public holidays, and assign schedules across a seven-day weekly shift roster grid. "
                "Teams without biometric hardware can also log weekly hours through Timesheets, syncing approved hours straight into attendance records and downloadable CSV reports. "
                "Next, let us review Leave Management."
            ),
        },
        {
            "id": "07",
            "slug": "leave_management",
            "module": "F. Leave Management",
            "route": "/company/leaves",
            "caption_title": "Leave & Comp-Off Management",
            "caption_text": "Configurable leave types, balances, holiday/weekend exclusion, approvals & comp-off credits",
            "narration": (
                "The Leave Management module automates leave policies, balances, and approvals for the entire company. "
                "H R configures annual quotas across casual, sick, earned, and custom leave types. "
                "When employees apply for full-day or half-day leave, the system automatically excludes weekends and company holidays when calculating leave days. "
                "Managers review pending requests alongside compensatory off credits, updating employee leave balances and attendance calendars instantly upon approval, with clean CSV exports for audits. "
                "All approved attendance and leave data feeds smoothly into Payroll."
            ),
        },
        {
            "id": "08",
            "slug": "payroll_management",
            "module": "G. Indian Payroll Management",
            "route": "/company/payroll",
            "caption_title": "Payroll & Statutory Compliance",
            "caption_text": "Effective-dated PF, ESI, PT & TDS rules, CTC structures, Loan EMIs, Payroll runs & A4 Payslips",
            "narration": (
                "Let us explore the Payroll Management module, designed for transparent Indian payroll processing. "
                "Administrators manage effective-dated statutory rules for P F, E S I, Professional Tax, T D S, and L W F without hardcoding rates. "
                "Each employee's salary structure, Old or New tax regime declaration, loss-of-pay days, and approved loan E M I instalments are brought together in monthly payroll runs. "
                "With one click, payroll teams process calculations, review totals, approve the run, publish printable A4 payslips, and export Salary Register and statutory CSV summaries. "
                "Let us see how employees experience these features inside Employee Self-Service."
            ),
        },
        {
            "id": "09",
            "slug": "employee_self_service",
            "module": "H. Employee Self-Service (ESS)",
            "route": "/company/my-profile",
            "caption_title": "Employee Self-Service & HR Letters",
            "caption_text": "Self profile updates, onboarding status, published payslips, leave & attendance, and HR letter requests",
            "narration": (
                "Through the Employee Self-Service portal, or E S S, staff members handle everyday H R requests independently. "
                "Employees can review their profile, update permitted contact details, check their onboarding checklist, mark daily attendance, submit leave requests, and download their published monthly payslips. "
                "They can also request official H R letters, such as bonafide or experience certificates, which H R issues on company letterhead for clean printing. "
                "This self-service experience saves H R hours of routine enquiries every week. "
                "Now let us look at Performance Management."
            ),
        },
        {
            "id": "10",
            "slug": "performance_management",
            "module": "I. Performance Management",
            "route": "/company/performance",
            "caption_title": "Performance & OKRs",
            "caption_text": "Appraisal cycles, weighted employee KRA/KPI goals, progress tracking & self/manager evaluations",
            "narration": (
                "The Performance Management module helps organisations align individual goals with business objectives. "
                "H R leaders launch financial-year appraisal cycles and assign measurable goals with clear weightages to each employee. "
                "Throughout the review period, goal completion progress is updated transparently alongside structured self-reviews and manager evaluations. "
                "This keeps performance discussions objective, documented, and continuous. "
                "Alongside performance, the platform also streamlines everyday workplace operations."
            ),
        },
        {
            "id": "11",
            "slug": "operations_lifecycle",
            "module": "Lifecycle Suite: Expenses, Assets, LMS & Offboarding",
            "route": "/company/expenses",
            "caption_title": "Expenses, Assets, Learning & Offboarding",
            "caption_text": "Expense claims with receipts, IT asset allocation, LMS training certificates & asset-gated F&F exit",
            "narration": (
                f"To support the complete employee lifecycle, {bs} H R connects four additional operational modules. "
                "Teams submit travel and expense claims with receipt uploads for finance reimbursement. "
                "I T administrators track company laptops and equipment assigned to staff, while the Learning module manages mandatory courses and completion certificates. "
                "When an employee resigns, Offboarding enforces asset return clearance before calculating leave encashment, gratuity, and full-and-final settlement, automatically revoking portal access upon completion. "
                "Next, let us view Reports and Analytics."
            ),
        },
        {
            "id": "12",
            "slug": "reports_analytics",
            "module": "J. Dashboard & HR Analytics (BI)",
            "route": "/company/dashboard",
            "caption_title": "HR Analytics & Business Intelligence",
            "caption_text": "7 BI tabs, global filters, directory drill-downs, INR payroll charts & CSV/Excel/PDF exports",
            "narration": (
                "All executive reporting now lives directly inside Dashboard and Reports as a seven-section Business Intelligence suite. "
                "Using the global filter toolbar, leaders can filter metrics by date range, department, branch, or employment type in their company timezone. "
                "On the Workforce tab, vertical and horizontal charts break down headcount by department, gender, employment type, tenure, and age, with click-through drill-down into the employee directory. "
                "Attendance and Leave tabs measure scheduled working days excluding holidays and weekly offs, alongside leave utilisation and balances. "
                "Payroll Analytics presents finalised Indian Rupee gross versus net pay and statutory P F, E S I, Professional Tax, and T D S deductions, protected by role permissions. "
                "Recruitment, Performance, and Training tabs complete the picture, with one-click C S V, Excel, and P D F exports. "
                "Finally, let us examine Administration and Access Control."
            ),
        },
        {
            "id": "13",
            "slug": "admin_access_control",
            "module": "K. Administration, RBAC & Workflows",
            "route": "/company/roles",
            "caption_title": "Administration, RBAC & Multi-Level Workflows",
            "caption_text": "User accounts, granular RBAC roles, multi-level approval workflows & real-time in-app notifications",
            "narration": (
                "Enterprise security and governance sit at the core of Administration and Access Control. "
                "Company administrators manage user accounts linked directly to the employee directory and can suspend or restore portal access instantly. "
                "Granular Role-Based Access Control lets businesses use standard H R, Payroll, Manager, and Employee roles or build custom permission sets tailored to company policy. "
                "Configurable multi-level approval workflows route requests cleanly across managers and finance teams, supported by real-time in-app notifications and audit logs."
            ),
        },
        {
            "id": "14",
            "slug": "closing_brand",
            "module": "Closing Sequence",
            "route": "/",
            "caption_title": f"{b} HR — One Platform. Every People Process.",
            "caption_text": "Simplify HR. Empower People. Accelerate Growth. · A Product by R2 Tech Solutions",
            "narration": (
                f"With {bs} H R, businesses can bring their people management processes together through one integrated platform. "
                "From employee management and attendance to leave, payroll, and workforce administration, our goal is to make H R operations simpler and more efficient. "
                f"Thank you for exploring {bs} H R from R two Tech Solutions. "
                "Let us build a better employee experience together."
            ),
        },
    ]


def write_script_markdown(out_path: Path):
    scenes = get_scenes()
    total_words = sum(len(s["narration"].split()) for s in scenes)
    lines = [
        f"# Complete Product Demonstration Narration Script — {BRAND_NAME} HR (R2 Tech Solutions)",
        "",
        f"- **Configurable Brand:** `{BRAND_NAME}` (spoken as `{BRAND_SPOKEN}`)",
        f"- **Voice Profile:** British-International English Female (`en-GB-SoniaNeural`)",
        f"- **Total Spoken Words:** {total_words} words (~{total_words / 122:.1f} minutes at ~122 WPM)",
        "",
        "---",
        "",
    ]
    for s in scenes:
        wc = len(s["narration"].split())
        lines.extend(
            [
                f"## Scene {s['id']}: {s['module']}",
                f"- **Screen / Route:** `{s['route']}`",
                f"- **Overlay Caption:** **{s['caption_title']}** — {s['caption_text']}",
                f"- **Word Count:** {wc} words (~{wc / 122 * 60:.0f}s)",
                "",
                f"> {s['narration']}",
                "",
                "---",
                "",
            ]
        )
    out_path.write_text("\n".join(lines), encoding="utf-8")
