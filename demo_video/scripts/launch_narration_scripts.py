"""
19-Part Narration Scripts for the Complete R2S HR Walkthrough (Full Launch Video)
featuring MedAxis Healthcare Solutions Pvt. Ltd. (Chennai, Tamil Nadu) and
an expanded 4-minute My ESS demonstration (Ajay Kumar -> Meera Iyer -> Ajay Kumar).

Environment Variables:
  HR_PRODUCT_BRAND      Brand display name (default: "R2S")
  HR_PRODUCT_TTS_NAME   Spoken brand pronunciation (default: "R two S")
  HR_TTS_VOICE          edge-tts voice (default: "en-GB-SoniaNeural")
  HR_LAUNCH_TTS_RATE    Speaking rate (default: "+0%" -> ~130-138 WPM natural British-English)
"""

import os
from pathlib import Path

BRAND_NAME = os.environ.get("HR_PRODUCT_BRAND", "R2S")
BRAND_SPOKEN = os.environ.get("HR_PRODUCT_TTS_NAME", "R two S")


def get_launch_scenes():
    b = BRAND_NAME
    bs = BRAND_SPOKEN
    return [
        {
            "id": "01",
            "slug": "r2s_introduction",
            "module": "1. R2S HRM Introduction",
            "title_card": f"{b} HR — Human Resource Management Platform",
            "title_sub": "A Smarter Way to Manage Your Workforce · A Product by R2 Tech Solutions",
            "caption_title": f"{b} HR — Enterprise Multi-Tenant HRMS",
            "caption_text": "One Platform. Every People Process. · A Product by R2 Tech Solutions",
            "narration": (
                f"Welcome to {bs} H R M, an enterprise Human Resource Management platform from R two Tech Solutions. "
                "Growing organisations need one connected system to manage hiring, onboarding, attendance, leave, payroll, performance, and employee self-service without spreadsheets or fragmented tools. "
                f"{bs} H R M brings every stage of the employee lifecycle together inside a modern, role-controlled cloud workspace. "
                "In this complete walkthrough, let us see how a real company runs its entire people operations on our platform."
            ),
        },
        {
            "id": "02",
            "slug": "medaxis_scenario",
            "module": "2. MedAxis Company Scenario",
            "title_card": "Customer Case Study: MedAxis Healthcare Solutions",
            "title_sub": "US Healthcare RCM & Medical Coding Delivery Centre · Chennai, Tamil Nadu",
            "caption_title": "MedAxis Healthcare Solutions Pvt. Ltd.",
            "caption_text": "Launching a Medical Coding & Healthcare RCM Delivery Centre in Chennai",
            "narration": (
                "Meet MedAxis Healthcare Solutions Private Limited, a healthcare revenue cycle management and medical coding company based in Chennai, Tamil Nadu. "
                "Having secured a new United States healthcare client, MedAxis is launching a dedicated delivery centre in Chennai. "
                "Leadership needs to structure eight departments, onboard an initial workforce of nineteen specialists, recruit certified medical coders, manage daily shifts and leave approvals, run Indian payroll in Rupees, and give staff a convenient self-service portal. "
                f"MedAxis selects {bs} H R M to power every workflow from day one."
            ),
        },
        {
            "id": "03",
            "slug": "company_setup",
            "module": "3. Company Setup",
            "title_card": "Part 3 · Company Profile & Subscription Setup",
            "title_sub": "Corporate Branding, Chennai Branch Localization & Enterprise Entitlements",
            "caption_title": "Company Setup & Enterprise Subscription",
            "caption_text": "MedAxis branding, Chennai Tidel Park address, Asia/Kolkata timezone & INR currency",
            "narration": (
                "Our journey begins with Company Setup as Chief Executive Officer Arjun Mehta signs into the MedAxis workspace. "
                "Inside Company Profile, administrators configure the legal entity name, registered Tidel Park address in Chennai, Tamil Nadu, official contact details, and corporate MedAxis logo. "
                "Regional settings lock in the Asia Kolkata timezone, Indian Rupee currency, and April financial year start so every attendance punch, leave accrual, and payslip follows consistent company standards. "
                "Under Subscription Details, MedAxis runs on the Enterprise plan with two hundred fifty employee seats and all twelve H R modules enabled."
            ),
        },
        {
            "id": "04",
            "slug": "departments_hierarchy",
            "module": "4. Departments & Organisational Hierarchy",
            "title_card": "Part 4 · Departments & Organisational Hierarchy",
            "title_sub": "8 Departments, 15 Designations & Interactive Multi-Tier Reporting Tree",
            "caption_title": "Departments, Designations & Org Chart",
            "caption_text": "CEO → CTO / CFO / HR / Operations → Medical Coding, QA & Training Teams",
            "narration": (
                "Next, H R Manager Ananya Sharma structures MedAxis inside Departments and Roles. "
                "Eight departments are configured cleanly: Management, I T, Finance, Human Resources, Operations, Medical Coding, Quality Assurance, and Training, alongside fifteen structured job designations with automatic reference codes and referential delete protection. "
                "Opening the interactive Organisation Chart reveals the full reporting hierarchy at a glance. "
                "At the top sits C E O Arjun Mehta, overseeing functional leaders across I T, Finance, H R, and Operations. "
                "Operations Manager Suresh Menon leads Medical Coding Manager Karthik Raman, Q A Manager Deepak Verma, and Training Lead Maria Joseph, while Inpatient Team Lead Meera Iyer and Outpatient Team Lead Vikram Rao guide senior and junior medical coders."
            ),
        },
        {
            "id": "05",
            "slug": "recruitment_openings_candidates",
            "module": "5. Recruitment — Openings & Candidates",
            "title_card": "Part 5 · Recruitment Management",
            "title_sub": "Job Openings (JO_10000+ID) & Structured Candidate Pipeline Entry",
            "caption_title": "Job Openings & Adding Candidates",
            "caption_text": "Medical Coder & QA Analyst requisitions with structured candidate intake",
            "narration": (
                "With the organisation structure in place, MedAxis begins hiring additional specialists for its Chennai coding floor. "
                "Inside Job Openings, H R creates requisitions for Medical Coder and Q A Analyst positions, specifying the department, Chennai work location, vacancy count, and experience criteria while the system assigns unique reference codes automatically. "
                "Moving to Applicant Tracking, recruiters register candidates directly against open requisitions, capturing contact numbers with country codes, gender, years of experience, and resume attachments. "
                "Every new applicant enters the recruitment pipeline clearly tagged at the Applied stage."
            ),
        },
        {
            "id": "06",
            "slug": "candidate_tracking_timeline",
            "module": "6. Candidate Tracking & Stage Timestamps",
            "title_card": "Part 6 · Candidate Tracking & Stage Audit Timeline",
            "title_sub": "Applied, Screening, Interview, Offered, Offer Accepted, Hired & Rejected",
            "caption_title": "Candidate Pipeline & Stage Timestamps",
            "caption_text": "Kavitha R (Screening) · David P (Rejected) · Aishwarya M (Offered) · Rohan S (Offer Accepted)",
            "narration": (
                "The Candidate Pipeline gives recruiters full visibility across every hiring stage without mixing outcomes. "
                "Here we see four MedAxis applicants at distinct milestones: Kavitha R in H R Screening while her coding credentials are verified; David P marked Rejected after his Q A technical assessment; Aishwarya M in Offered status awaiting confirmation; and Rohan S marked Offer Accepted and ready to join. "
                "Clicking the stage Timeline icon expands a chronological audit log recording the exact date, timestamp, duration between stages, actor, and review notes for every move from Applied through Interview and Offer."
            ),
        },
        {
            "id": "07",
            "slug": "interview_management",
            "module": "7. Interview Management",
            "title_card": "Part 7 · Interview Scheduling & Directory Panels",
            "title_sub": "Assigning Internal MedAxis Managers & Team Leads as Interview Panelists",
            "caption_title": "Interview Scheduling & Panel Assignment",
            "caption_text": "Selecting panelists directly from Employee Directory & tracking interview slots",
            "narration": (
                "Let us see how H R schedules and tracks candidate interviews cleanly. "
                "When scheduling an interview for an applicant, H R chooses the date, time, and video or in-person interview mode, then selects technical panelists directly from the MedAxis Employee Directory. "
                "Here, Medical Coding Manager Karthik Raman and Inpatient Team Lead Meera Iyer are assigned from the live directory rather than typed manually, ensuring accurate panel accountability. "
                "Scheduling automatically moves the candidate into the Interview stage and records a permanent timestamped entry in the stage history along with interviewer feedback."
            ),
        },
        {
            "id": "08",
            "slug": "offer_management",
            "module": "8. Offer Management",
            "title_card": "Part 8 · Role-Based Offer Rollout & Digital Acceptance",
            "title_sub": "Role Salary Bands, Editable Candidate CTC & Tokenized Offer Acceptance Links",
            "caption_title": "Offer Management & Compensation Breakup",
            "caption_text": "Pull role CTC templates, adjust per candidate & issue digital acceptance links",
            "narration": (
                "Once a candidate clears interviews, H R moves to Offer Management. "
                "First, Role Salary Bands let MedAxis store standard annual C T C templates per designation, such as four lakh eighty thousand Rupees for Medical Coders and five lakh forty thousand Rupees for Q A Analysts. "
                "Clicking Release Offer opens the candidate offer form pre-filled with Basic, H R A, Conveyance, Special Allowance, statutory applicability, joining date, and terms, while allowing H R to tailor compensation before release. "
                "Upon release, the platform generates a unique offer number and emails a secure digital acceptance link; as soon as a candidate like Rohan S signs online, H R receives an immediate alert and the stage updates automatically to Offer Accepted."
            ),
        },
        {
            "id": "09",
            "slug": "employee_joining",
            "module": "9. Employee Joining & Conversion",
            "title_card": "Part 9 · Candidate Joining & Employee ID Generation",
            "title_sub": "Converting Offer-Accepted Rohan S into EMP-0020 (20th MedAxis Employee)",
            "caption_title": "Confirming Joining & Onboarding Conversion",
            "caption_text": "Rohan S converts from Offer Accepted to EMP-0020 with compensation auto-linked",
            "narration": (
                "An issued offer does not add headcount until the candidate actually joins. "
                "Today, Rohan S reports to the Chennai centre, and H R clicks Process Hire directly on his Offer Accepted row. "
                "With one confirmation, the system converts Rohan into an official employee record, assigns sequential Employee I D E M P zero zero two zero, inherits his accepted salary structure into Payroll, creates his initial onboarding checklist, and updates his candidate stage to Hired. "
                "Opening the Employee Directory immediately confirms that MedAxis has grown smoothly from its initial nineteen employees to twenty team members with zero duplicate entry."
            ),
        },
        {
            "id": "10",
            "slug": "employee_directory",
            "module": "10. Employee Directory",
            "title_card": "Part 10 · Employee Master & Directory",
            "title_sub": "Centralized Workforce Profiles, Personal Details & Lifecycle Audit History",
            "caption_title": "MedAxis Employee Directory (20 Employees)",
            "caption_text": "Department filters, detailed profile tabs, documents & onboarding tracking",
            "narration": (
                "The Employee Directory serves as MedAxis's single source of truth for workforce records. "
                "H R can search by name or code and filter by department, designation, branch, or status across all twenty staff members. "
                "Opening Medical Coder Ajay Kumar's profile, E M P zero zero one two, displays structured tabs for Employment Information, Personal and Emergency Contacts, masked Bank and Statutory numbers, Onboarding Tasks, verified Documents, and complete Lifecycle History. "
                "From this same workspace, H R can provision employee self-service access or deactivate accounts automatically if an employee exits."
            ),
        },
        {
            "id": "11",
            "slug": "user_access_accounts",
            "module": "11. User Access & Role-Based Control",
            "title_card": "Part 11 · User Access & RBAC Permissions",
            "title_sub": "Role Governance Across Executive, HR, Manager, Finance & Employee Accounts",
            "caption_title": "Role-Based Access Control (RBAC)",
            "caption_text": "Granular backend & menu enforcement across Company Admin, HR, Managers & Employees",
            "narration": (
                "Enterprise security ensures every team member sees only what their role permits. "
                "Inside User Management and Role Management, system roles are mapped clearly across MedAxis: Chief Executive Officer Arjun Mehta holds Company Admin access; H R Manager Ananya Sharma holds full H R Admin privileges across all modules; H R Executive Divya Krishnan manages daily operations without payroll disbursement; Chief Financial Officer Rahul Kapoor oversees Finance and payroll approvals; functional leaders and team leads such as Meera Iyer hold Department and Reporting Manager permissions; while Medical Coders like Ajay Kumar hold standard Employee access. "
                "Every permission is enforced strictly on the backend APIs as well as in the sidebar menu."
            ),
        },
        {
            "id": "12a",
            "slug": "my_ess_login_dashboard",
            "module": "12A. My ESS — Employee Login & Dashboard",
            "title_card": "Part 12 · My ESS (Employee Self-Service)",
            "title_sub": "Ajay Kumar (EMP-0012 · Medical Coder) · Role-Scoped Employee Experience",
            "caption_title": "My ESS — Login & Personal Dashboard",
            "caption_text": "Ajay Kumar signs in: HR Admin modules hidden · Clean unified My ESS hub",
            "narration": (
                "Now let us explore one of the most important capabilities in the platform: My E S S, which stands for My Employee Self-Service. "
                "To demonstrate the authentic employee experience, Medical Coder Ajay Kumar, Employee I D E M P zero zero one two, signs into his own authorised account. "
                "Notice the sidebar immediately: administrative modules such as Employee Directory, Recruitment, Payroll Processing, and User Management are completely hidden. "
                "Instead, everything Ajay needs is grouped neatly under My E S S. "
                "His My Dashboard landing screen displays four real-time personal cards: today's attendance status with one-click Punch In, available leave balance, his latest net payslip amount, and unread notifications alongside recent company announcements and quick shortcuts."
            ),
        },
        {
            "id": "12b",
            "slug": "my_ess_profile_documents_attendance",
            "module": "12B. My ESS — Profile, Documents & Attendance",
            "title_card": "My ESS · Profile, Verified Documents & Attendance",
            "title_sub": "H R-Controlled Employment Info, Self-Editable Contacts, Documents & Daily Logs",
            "caption_title": "My Profile, Documents & Attendance",
            "caption_text": "View employment data & verified docs, edit personal contacts, punch in & check logs",
            "narration": (
                "Opening My Profile and Documents, Ajay reviews his H R-controlled employment details: Employee Code E M P zero zero one two, Medical Coding department, Chennai branch, joining date, and Reporting Manager Meera Iyer. "
                "While core employment and statutory records remain locked to H R, Ajay can update his personal contact phone, residential address, and emergency contact details directly. "
                "Just below, My Documents gives Ajay secure access to his verified MedAxis Appointment Letter, A A P C coding certificate, and P A N verification, plus a form to upload new supporting files. "
                "Next, inside My Attendance, Ajay marks his daily check-in, reviews his recent attendance log including any late arrivals, submits an attendance regularization request if needed, and can log non-biometric weekly hours inside My Timesheets."
            ),
        },
        {
            "id": "12c",
            "slug": "my_ess_leave_apply",
            "module": "12C. My ESS — Applying for Leave",
            "title_card": "My ESS · Leave Balance & Leave Application",
            "title_sub": "Ajay Kumar Checks Balances & Submits a 1-Day Casual Leave Request",
            "caption_title": "My Leave — Applying for Casual Leave",
            "caption_text": "Review CL/SL/EL balances, select date & reason, and submit into approval workflow",
            "narration": (
                "Now let us walk through a real My Leave workflow. "
                "Ajay needs one day of casual leave next week for a family appointment. "
                "Inside My Leave under My E S S, he sees his current balances at a glance: twelve Casual Leave days, ten Sick Leave days, and fifteen Earned Leave days available. "
                "He selects Casual Leave, chooses the leave date, enters a concise reason, and submits the application. "
                "Immediately, the request appears in My Leave Applications marked Pending, routes into the reporting approval workflow, and notifies his Reporting Manager Meera Iyer."
            ),
        },
        {
            "id": "12d",
            "slug": "my_ess_manager_approval",
            "module": "12D. My ESS — Manager Approval & Balance Sync",
            "title_card": "My ESS · Reporting Manager Approval (Meera Iyer)",
            "title_sub": "Inpatient Team Lead Reviews & Approves Ajay's Request via My Team",
            "caption_title": "Manager Approval & Updated Leave Balance",
            "caption_text": "Meera Iyer (EMP-0008) approves in My Team → Ajay's status & CL balance update",
            "narration": (
                "Let us switch to Inpatient Team Lead Meera Iyer, Employee I D E M P zero zero zero eight, to see the manager perspective. "
                "Opening My Team under My E S S, Meera views only her assigned Medical Coding team members, today's team attendance, and upcoming team leaves. "
                "Ajay's pending Casual Leave request appears right in her approval queue with the requested date and day count. "
                "Meera clicks Approve, finalizing the workflow in one click. "
                "Returning to Ajay's My E S S session, his My Leave screen now displays Approved status and his Casual Leave balance has automatically adjusted from twelve days to eleven days left."
            ),
        },
        {
            "id": "12e",
            "slug": "my_ess_salary_payslips_requests_conclusion",
            "module": "12E. My ESS — Payslips, Salary, Requests & Benefits",
            "title_card": "My ESS · Payslips, Salary Structure, Requests & Notifications",
            "title_sub": "CTC Breakup, A4 PDF Payslips, Unified My Requests Hub & Noticeboard",
            "caption_title": "My Payslips, Salary, Requests & Noticeboard",
            "caption_text": "Active INR CTC breakup, printable monthly payslip, My Requests tabs & announcements",
            "narration": (
                "Next, Ajay opens My Payslips and Salary. "
                "At the top, My Active Salary Structure presents his transparent Rupee C T C breakup — Basic, H R A, Special Allowance, and statutory applicability — in view-only mode so salaries can never be altered by employees. "
                "Below, he opens his published monthly payslip showing exact gross earnings, P F and Tax deductions, and net take-home pay, ready to print or download as a clean P D F alongside his annual Tax Declaration. "
                "Under My Requests, Ajay can submit and track H R Letters, Expense Claims, Salary Advances, or Exit requests from one tabbed screen, while Noticeboard and Policies keeps him informed on company announcements and HIPAA policies. "
                "Through My E S S, employees complete everyday H R tasks independently while managers approve smoothly and H R eliminates repetitive manual follow-ups."
            ),
        },
        {
            "id": "13",
            "slug": "attendance_shift_management",
            "module": "13. Attendance & Shift Management",
            "title_card": "Part 13 · Attendance & Shift Administration",
            "title_sub": "General Shift (09:00–18:00), US RCM Shift, Shift Roster & Holiday Calendar",
            "caption_title": "Attendance, Shifts, Roster & Holidays",
            "caption_text": "General & US RCM coding shifts, weekly team roster & scheduled attendance logs",
            "narration": (
                "Returning to H R Manager Ananya Sharma's administrative view, let us inspect Attendance and Shift Management. "
                "MedAxis operates a standard Chennai General Shift from nine A M to six P M with a fifteen-minute grace period and Saturday-Sunday weekly offs, alongside a secondary U S R C M Coding Shift from two P M to eleven P M for outpatient overlap staff. "
                "The Shift Roster displays weekly assignments across teams, while the Attendance dashboard summarizes checked-in, on-time, and late staff without wrongly flagging unscheduled or holiday dates as absent. "
                "Administrators can also review regularization queues and export verified CSV attendance registers."
            ),
        },
        {
            "id": "14",
            "slug": "leave_management",
            "module": "14. Leave Management",
            "title_card": "Part 14 · Enterprise Leave Administration",
            "title_sub": "Leave Types, Annual Quotas, Approval Audit Queue & Balance Tracking",
            "caption_title": "H R Leave Management & Policies",
            "caption_text": "Configure CL/SL/EL policies, review organization-wide leaves & export registers",
            "narration": (
                "Inside Leave Management, H R administrators gain a complete company-wide view of all leave categories, annual quotas, and approval workflows. "
                "Casual Leave, Sick Leave, and Earned Leave policies automatically exclude configured company holidays and weekly off days when calculating leave days requested. "
                "H R can monitor Ajay's newly approved leave alongside all department requests, track remaining balances accurately, review compensatory-off credits, and download clean C S V leave reports whenever required."
            ),
        },
        {
            "id": "15",
            "slug": "payroll_management",
            "module": "15. Payroll Management",
            "title_card": "Part 15 · Indian Payroll & Statutory Processing",
            "title_sub": "Salary Structures, Tamil Nadu PT/PF/ESI/TDS Rules, Runs & Payslips (INR)",
            "caption_title": "Indian Payroll Processing & Statutory Config",
            "caption_text": "Salary structures, finalized monthly payroll runs & downloadable INR payslips",
            "narration": (
                "Payroll Management handles end-to-end Indian salary calculation using effective-dated statutory configuration rather than hardcoded tax tables. "
                "Administrators review employee C T C structures under Salary and C T C, verify Tamil Nadu Professional Tax, Provident Fund, E S I, and Income Tax rules under Statutory Rules, and process monthly payroll runs in Indian Rupees. "
                "Once a run is reviewed and finalized, the platform publishes itemized employee payslips, generates bank transfer and statutory registers, and locks historical calculations cleanly for audit integrity."
            ),
        },
        {
            "id": "16",
            "slug": "performance_training",
            "module": "16. Performance & Training",
            "title_card": "Part 16 · Performance OKRs & Training LMS",
            "title_sub": "Medical Coding Accuracy Goals, Chart Productivity, QA Audits & HIPAA Courses",
            "caption_title": "Performance OKRs & Healthcare LMS",
            "caption_text": "Coding accuracy >=98.5%, chart productivity KPIs, QA audit ratings & HIPAA training",
            "narration": (
                "To sustain client service quality in healthcare coding, MedAxis pairs Performance Management with its Learning portal. "
                "Within the active appraisal cycle, weighted O K R goals track key medical coding outcomes: maintaining at least ninety-eight point five percent I C D ten coding accuracy, completing weekly chart targets, and achieving zero Q A audit escalations. "
                "Self and manager evaluations capture structured quality ratings, while the Training module tracks mandatory H I P A A privacy and medical coding certification courses, issuing digital completion certificates automatically when staff reach one hundred percent."
            ),
        },
        {
            "id": "17",
            "slug": "hr_analytics_reports",
            "module": "17. HR Analytics & Reports (BI)",
            "title_card": "Part 17 · HR Analytics & Business Intelligence",
            "title_sub": "7 Live BI Tabs, Global Filters, Department Drill-Downs & CSV / Excel / PDF Exports",
            "caption_title": "Dashboard & HR Business Intelligence",
            "caption_text": "Live 20-employee MedAxis metrics across Workforce, Attendance, Leave, Payroll & Hiring",
            "narration": (
                "All operational data across MedAxis converges inside Dashboard and Reports, a seven-section Business Intelligence suite powered directly by PostgreSQL records. "
                "Leadership filters metrics by date range, department, Chennai branch, or employment type from the global filter bar. "
                "Overview displays eight live K P Is, while the Workforce tab reveals department headcount across Medical Coding, Q A, and Operations, gender ratios, tenure, and age distributions with click-through drill-down to the directory. "
                "Attendance, Leave, Payroll in Indian Rupees, Recruitment Funnel, and Performance tabs complete the analytics picture, with one-click C S V, Excel, and P D F exports."
            ),
        },
        {
            "id": "18",
            "slug": "management_benefits",
            "module": "18. Management Benefits",
            "title_card": "Part 18 · Strategic Benefits for Leadership & HR",
            "title_sub": "Auditability, Role Security, Faster Hiring & Empowered Employees",
            "caption_title": f"Why Growing Teams Choose {b} HRM",
            "caption_text": "Unified employee lifecycle · Strict role isolation · Real-time executive visibility",
            "narration": (
                f"For MedAxis leadership and H R teams, {bs} H R M delivers measurable operational clarity across every department. "
                "Hiring teams convert accepted offers into onboarded staff without re-entering data; employees handle profile updates, attendance, leave, and payslips independently inside My E S S; managers approve team requests transparently; and executives gain live workforce, payroll, and attrition analytics without manual spreadsheet consolidation."
            ),
        },
        {
            "id": "19",
            "slug": "professional_closing",
            "module": "19. Professional Closing",
            "title_card": f"{b} HR — One Platform. Every People Process.",
            "title_sub": "Simplify HR. Empower People. Accelerate Growth. · A Product by R2 Tech Solutions",
            "caption_title": f"{b} HR — A Product by R2 Tech Solutions",
            "caption_text": "One Platform. Every People Process.",
            "narration": (
                f"With {bs} H R M from R two Tech Solutions, organisations can unify recruitment, core H R, employee self-service, attendance, leave, payroll, performance, and business intelligence inside one secure cloud platform. "
                f"Thank you for joining this complete walkthrough of {bs} H R M. "
                "Let us simplify H R, empower your people, and accelerate your growth together."
            ),
        },
    ]


def write_launch_script_markdown(out_md: Path, scenes: list[dict] | None = None):
    if scenes is None:
        scenes = get_launch_scenes()
    lines = [
        f"# {BRAND_NAME} HRM — Complete Launch Video Narration Script (MedAxis Edition)\n",
        f"- **Spoken Brand:** `{BRAND_SPOKEN}`",
        f"- **Demo Company:** MedAxis Healthcare Solutions Pvt. Ltd. (Chennai, Tamil Nadu)",
        f"- **Voice Profile:** `en-GB-SoniaNeural` (Neutral British-International Female)\n",
    ]
    total_words = 0
    for sc in scenes:
        wc = len(sc["narration"].split())
        total_words += wc
        lines.append(f"## Scene {sc['id']} — {sc['module']} ({wc} words)")
        lines.append(f"- **Overlay Caption:** `{sc['caption_title']}` — {sc['caption_text']}")
        lines.append(f"\n> {sc['narration']}\n")
    lines.append(f"\n**Total Spoken Word Count:** {total_words} words\n")
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(lines), encoding="utf-8")
