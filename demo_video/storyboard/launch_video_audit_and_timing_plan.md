# R2S HRM — Complete Launch Video Audit, My ESS Inventory & Timing Plan

## 1. Implementation & My ESS Feature Inventory (Verified Against Codebase)

| Feature | Classification | Verified Application Behavior |
|---|---|---|
| **Employee Login & Role Scoping** | **Fully Implemented** | `EMPLOYEE` login routes to `My ESS` sidebar group; HR-Admin-only modules (Directory, Recruitment, Payroll Runs, Users, Roles, Analytics) are hidden in UI and blocked (`403`) on backend APIs. |
| **My Dashboard (`/company/dashboard`)** | **Fully Implemented** | `EssDashboardPage` shows 4 live KPIs (Today's Attendance with quick Punch-In/Out, Leave Balance, Latest Net Payslip / Active CTC, Unread Notifications & Actions), Announcements & Quick Access links. |
| **My Profile (`/company/my-profile`)** | **Fully Implemented** | Displays HR-controlled employment details (`EMP-0012`, Department, Designation, Branch, Reporting Manager, DOJ, masked PAN/Bank) and employee-editable phone, personal email, address & emergency contacts. |
| **My Documents (`/company/my-profile`)** | **Fully Implemented** | Lists verified HR-uploaded and employee-uploaded documents with Open/Download links plus self-upload (`POST /api/v1/company/hr/ess/documents/`). E-signature is not claimed (not implemented). |
| **My Attendance (`/company/my-attendance`)** | **Fully Implemented** | Daily web Punch-In/Out, personal attendance logs (Present, Late, minutes late, work hours), attendance regularization request submission & status tracking, plus non-biometric `My Timesheets` (`/company/my-timesheets`). |
| **My Leave (`/company/my-leaves`)** | **Fully Implemented** | Shows CL/SL/EL balances, full/half-day leave application form, `My Leave Applications` status tracker, and Comp-Off credit requests. |
| **Reporting Manager Approval (`/company/my-team`)** | **Fully Implemented** | `REPORTING_MANAGER` (Meera Iyer) views assigned team members, today's team attendance, and approves/rejects pending leave requests; Ajay's balance & status update live. |
| **My Payslips (`/company/my-payslips`)** | **Fully Implemented** | Lists published monthly payslips with gross earnings, deductions, TDS, net pay, printable/downloadable PDF modal (`PrintablePayslipModal`), and IT Tax Declaration form. |
| **My Salary (`/company/my-payslips`)** | **Fully Implemented (View-Only)** | `My Active Salary Structure` card displays Annual CTC, Monthly Gross, Basic, HRA, Special Allowance, Tax Regime, Work State, and PF/ESI/PT/LWF applicability badges (read-only). |
| **My Requests (`/company/my-requests`)** | **Fully Implemented** | Tabbed self-service hub combining HR Letters, Expense Claims, Loans & Advances, and Resignation & Exit requests. |
| **Notifications & Noticeboard** | **Fully Implemented** | Header `NotificationBell` (unread count + mark read) and `Noticeboard & Policies` (`/company/noticeboard`) with policy acknowledgements. |

---

## 2. Outdated Video Scene Audit (Part 17)

| Previous Scene (`r2s_hr_product_demo.mp4` v1) | Status | Replacement / Action in 19-Part Launch Video |
|---|---|---|
| `01_opening_brand` (36.5s) | **REGENERATE** | Updated Scene `01` (`r2s_introduction`) + new Scene `02` (`medaxis_scenario`) introducing **MedAxis Healthcare Solutions Pvt. Ltd. (Chennai)**. |
| `02_company_dashboard` (Old Admin Cards) | **RE-RECORD** | Replaced by Scene `03` (`company_setup`: MedAxis Profile, Logo & Subscription) and Scene `17` (`hr_analytics_reports`: BI Dashboard). |
| `03_organisation_management` (Northstar) | **RE-RECORD** | Replaced by Scene `04` (`departments_hierarchy`) showing MedAxis's 8 departments, 15 designations & 19-employee Org Chart. |
| `04_employee_management` (Northstar) | **RE-RECORD** | Replaced by Scene `10` (`employee_directory`: 20 MedAxis staff + Ajay `EMP-0012` multi-tab profile). |
| `05_recruitment_onboarding` (Northstar) | **RE-RECORD + SPLIT** | Split into slow-paced Scenes `05` (Openings/Candidates), `06` (Pipeline & Stage Timestamps), `07` (Interviews & Directory Panel), `08` (Salary Bands & Offers), `09` (Rohan S joining as `EMP-0020`). |
| `06_attendance_shifts` (Northstar) | **RE-RECORD + RE-EDIT** | Replaced by Scene `13` (`attendance_shift_management`: Chennai General Shift 09:00–18:00 & US RCM Shift). |
| `07_leave_management` (Northstar) | **RE-RECORD** | Replaced by Scene `14` (`leave_management`: HR leave policies, Ajay's approved leave & CSV export). |
| `08_payroll_management` (Northstar) | **RE-RECORD** | Replaced by Scene `15` (`payroll_management`: INR CTC, Tamil Nadu statutory rules, approved run & payslips). |
| `09_employee_self_service` (Old ESS — broken `/company/hr-letters` link) | **RE-RECORD + EXPAND** | Replaced by comprehensive 5-segment **Part 12 (`12a`–`12e`) My ESS** walkthrough (~4.5 min) using **Ajay Kumar (`EMP-0012`)** & **Meera Iyer (`EMP-0008`)**. |
| `10_performance_management` (Northstar) | **RE-RECORD** | Replaced by Scene `16` (`performance_training`: Coding accuracy `>=98.5%`, QA review & HIPAA LMS). |
| `11_operations_lifecycle` (Condensed Mix) | **RE-EDIT / INTEGRATE** | Admin & ESS requests, assets, and training integrated smoothly into Scenes `12b`, `12e`, and `16`. |
| `12_reports_analytics` | **RE-RECORD** | Updated as Scene `17` (`hr_analytics_reports`) against live 20-employee MedAxis PostgreSQL data. |
| `13_admin_access_control` | **RE-RECORD** | Repositioned cleanly as Scene `11` (`user_access_accounts`: MedAxis CEO/HR/Manager/Employee RBAC governance). |
| `14_closing_brand` | **REGENERATE** | Updated as Scenes `18` (`management_benefits`) and `19` (`professional_closing`). |
| Standalone Module Videos (`core-hr.mp4`, `reports.mp4`, etc.) | **KEEP** | Left untouched per Part 1 strict scope; only `FULL_TOUR` (`full-product-tour.mp4` / `r2s_hr_product_demo.mp4`) is updated. |

---

## 3. Scene-by-Scene Timing Plan (Verified Audio Durations + Visual Pacing)

Voice: `en-GB-SoniaNeural` (`rate=+0%`, average **132.6 WPM**, **2,197 words**, **994.4s** spoken narration).
Each segment displays a **3.5s** title card (scenes `03`–`18`) followed seamlessly by pre-loaded `1920x1080 @ 30 FPS` live application footage. Narration starts at `Scene Start + 3.5s` (immediately after the title card clears onto the ready screen) and finishes cleanly **~2.0s** before the next scene transitions.

| Clip | Module / Title | Spoken (s) | Scene Dur (s) | Narration Offset (s) | Application Screen Shown |
|---|---|---:|---:|---:|---|
| `01` | R2S HRM Introduction | 36.0 | 40.5 | 1.5 | Opening Brand Title Card (`R2S HR`) |
| `02` | MedAxis Company Scenario | 39.8 | 44.5 | 1.5 | MedAxis Case Study Card → `/login` Screen |
| `03` | Company Setup | 43.2 | 50.0 | 3.8 | `/company/profile` & `/company/subscription` |
| `04` | Departments & Hierarchy | 56.1 | 63.0 | 3.8 | `/company/organization` & `/company/org-chart` |
| `05` | Recruitment — Openings | 43.3 | 50.5 | 3.8 | `/company/recruitment/jobs` & `Add Candidate` |
| `06` | Candidate Tracking & Timestamps | 40.1 | 47.0 | 3.8 | `/company/recruitment/tracking` (4 candidates + Timeline drawer) |
| `07` | Interview Management | 39.5 | 46.5 | 3.8 | `/company/recruitment/tracking` (Schedule Interview + Directory panel) |
| `08` | Offer Management | 49.6 | 56.5 | 3.8 | Role Salary Bands & `Release Employment Offer` |
| `09` | Employee Joining | 42.1 | 49.0 | 3.8 | `Process Hire` on Rohan S → `EMP-0020` in Directory |
| `10` | Employee Directory | 43.0 | 50.0 | 3.8 | `/company/employees` (20 staff) & `EMP-0012` Profile tabs |
| `11` | User Access & Accounts | 48.5 | 55.5 | 3.8 | `/company/users` & `/company/roles` (CEO/HR/Manager/Employee RBAC) |
| `12a` | My ESS — Login & Dashboard | 52.8 | 60.0 | 3.8 | Ajay Kumar (`EMP-0012`) Login → `/company/dashboard` (`My Dashboard`) |
| `12b` | My ESS — Profile, Docs & Attendance | 56.0 | 63.0 | 3.8 | `/company/my-profile` + `/company/my-attendance` + `/company/my-timesheets` |
| `12c` | My ESS — Apply Casual Leave | 38.6 | 45.5 | 3.8 | `/company/my-leaves` (CL 12d balance → submit 1-day CL) |
| `12d` | My ESS — Manager Approval | 42.2 | 49.5 | 3.8 | Meera Iyer (`EMP-0008`) `/company/my-team` Approve → Ajay updated balance |
| `12e` | My ESS — Payslips, Salary & Requests | 59.5 | 66.5 | 3.8 | `/company/my-payslips`, `/company/my-requests`, `/company/noticeboard` |
| `13` | Attendance & Shift Management | 44.0 | 51.0 | 3.8 | `/company/shifts`, `/company/shift-roster`, `/company/attendance` |
| `14` | Leave Management (HR) | 34.0 | 41.0 | 3.8 | `/company/leaves` (policies, team queue, CSV export) |
| `15` | Payroll Management | 40.1 | 47.0 | 3.8 | `/company/payroll/compensation`, `statutory`, `/company/payroll` & PDF |
| `16` | Performance & Training | 40.6 | 47.5 | 3.8 | `/company/performance` & `/company/training` |
| `17` | HR Analytics & Reports (BI) | 47.6 | 54.5 | 3.8 | `/company/dashboard` (7 BI Tabs, Filters & Exports) |
| `18` | Management Benefits | 31.8 | 38.5 | 3.8 | Executive Summary across Analytics & Org Governance |
| `19` | Professional Closing | 26.1 | 31.5 | 1.5 | Closing Brand Card (`R2S HR` · R2 Tech Solutions) |
| **Total** | **19 Parts (23 Segments)** | **994.4s** | **~1,160s (~19.3–20.5m)** | — | **Full Launch Video (`1920x1080 @ 30 FPS`)** |
