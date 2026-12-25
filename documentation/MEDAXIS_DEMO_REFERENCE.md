# MedAxis Demo Company Reference (`MEDAXIS_DEMO_REFERENCE.md`)

> **Isolation Guarantee:** All MedAxis demo records live inside a single dedicated SaaS tenant (`MedAxis Healthcare Solutions Pvt. Ltd.`) in PostgreSQL (`r2s_hrms`), strictly isolated by `tenant_id` and PostgreSQL Row-Level Security (RLS). All data is fictional; no real patient or customer records are used.

---

## 1. Demo Company & Tenant Reference

- **Company Name:** MedAxis Healthcare Solutions Pvt. Ltd.
- **Legal Entity:** MedAxis Healthcare Solutions Private Limited
- **Industry / Scenario:** Medical Coding, Medical Billing & Healthcare Revenue Cycle Management (RCM) — US Healthcare Delivery Centre Launch
- **Location:** Module 402, 4th Floor, Tidel Park, Taramani, Chennai, Tamil Nadu – 600113, India
- **Branch:** `Chennai Delivery Centre` (`HQ-01`)
- **Timezone / Currency:** `Asia/Kolkata` / `INR (₹)`
- **Plan:** `R2S Enterprise` (all modules enabled, `employee_limit = 250`)
- **How to Locate in Database:**
  ```sql
  SELECT id, tenant_code, company_name, status
  FROM tenants_tenant
  WHERE company_name = 'MedAxis Healthcare Solutions Pvt. Ltd.';
  ```

---

## 2. Departments

| Code | Department | Department Head |
|---|---|---|
| `DEP_MGT` | Management | Arjun Mehta (`EMP-0001`) |
| `DEP_IT` | IT | Priya Nair (`EMP-0002`) |
| `DEP_FIN` | Finance | Rahul Kapoor (`EMP-0003`) |
| `DEP_HR` | Human Resources | Ananya Sharma (`EMP-0004`) |
| `DEP_OPS` | Operations | Suresh Menon (`EMP-0006`) |
| `DEP_MCOD` | Medical Coding | Karthik Raman (`EMP-0007`) |
| `DEP_QA` | Quality Assurance | Deepak Verma (`EMP-0016`) |
| `DEP_TRN` | Training | Maria Joseph (`EMP-0018`) |

---

## 3. Initial Employee Master (19 Employees) & Reporting Hierarchy

| Employee ID | Name | Designation | Department | Reporting Manager | Login Email (`@medaxisdemo.example`) | System Access Role |
|---|---|---|---|---|---|---|
| `EMP-0001` | Arjun Mehta | CEO | Management | — | `arjun.mehta@medaxisdemo.example` | `COMPANY_ADMIN` |
| `EMP-0002` | Priya Nair | CTO | IT | Arjun Mehta (`EMP-0001`) | `priya.nair@medaxisdemo.example` | `DEPARTMENT_MANAGER` |
| `EMP-0003` | Rahul Kapoor | CFO | Finance | Arjun Mehta (`EMP-0001`) | `rahul.kapoor@medaxisdemo.example` | `FINANCE_USER` + `DEPARTMENT_MANAGER` |
| `EMP-0004` | Ananya Sharma | HR Manager | Human Resources | Arjun Mehta (`EMP-0001`) | `ananya.sharma@medaxisdemo.example` | `HR_ADMIN` |
| `EMP-0005` | Divya Krishnan | HR Executive | Human Resources | Ananya Sharma (`EMP-0004`) | `divya.krishnan@medaxisdemo.example` | `HR_EXECUTIVE` |
| `EMP-0006` | Suresh Menon | Operations Manager | Operations | Arjun Mehta (`EMP-0001`) | `suresh.menon@medaxisdemo.example` | `DEPARTMENT_MANAGER` |
| `EMP-0007` | Karthik Raman | Medical Coding Manager | Medical Coding | Suresh Menon (`EMP-0006`) | `karthik.raman@medaxisdemo.example` | `DEPARTMENT_MANAGER` |
| `EMP-0008` | Meera Iyer | Inpatient Team Lead | Medical Coding | Karthik Raman (`EMP-0007`) | `meera.iyer@medaxisdemo.example` | `REPORTING_MANAGER` |
| `EMP-0009` | Vikram Rao | Outpatient Team Lead | Medical Coding | Karthik Raman (`EMP-0007`) | `vikram.rao@medaxisdemo.example` | `REPORTING_MANAGER` |
| `EMP-0010` | Sanjay Kumar | Senior Medical Coder | Medical Coding | Meera Iyer (`EMP-0008`) | `sanjay.kumar@medaxisdemo.example` | `EMPLOYEE` |
| `EMP-0011` | Nisha Thomas | Senior Medical Coder | Medical Coding | Vikram Rao (`EMP-0009`) | `nisha.thomas@medaxisdemo.example` | `EMPLOYEE` |
| `EMP-0012` | Ajay Kumar | Medical Coder | Medical Coding | Meera Iyer (`EMP-0008`) | `ajay.kumar@medaxisdemo.example` | `EMPLOYEE` *(My ESS Demo User)* |
| `EMP-0013` | Lakshmi Devi | Medical Coder | Medical Coding | Meera Iyer (`EMP-0008`) | `lakshmi.devi@medaxisdemo.example` | `EMPLOYEE` |
| `EMP-0014` | Naveen Raj | Medical Coder | Medical Coding | Vikram Rao (`EMP-0009`) | `naveen.raj@medaxisdemo.example` | `EMPLOYEE` |
| `EMP-0015` | Sneha Patel | Medical Coder | Medical Coding | Vikram Rao (`EMP-0009`) | `sneha.patel@medaxisdemo.example` | `EMPLOYEE` |
| `EMP-0016` | Deepak Verma | QA Manager | Quality Assurance | Suresh Menon (`EMP-0006`) | `deepak.verma@medaxisdemo.example` | `DEPARTMENT_MANAGER` |
| `EMP-0017` | Pooja Reddy | QA Analyst | Quality Assurance | Deepak Verma (`EMP-0016`) | `pooja.reddy@medaxisdemo.example` | `EMPLOYEE` |
| `EMP-0018` | Maria Joseph | Training Lead | Training | Suresh Menon (`EMP-0006`) | `maria.joseph@medaxisdemo.example` | `DEPARTMENT_MANAGER` |
| `EMP-0019` | Hari Prasad | IT Support Engineer | IT | Priya Nair (`EMP-0002`) | `hari.prasad@medaxisdemo.example` | `EMPLOYEE` |

*After the recruitment joining demonstration completes, **Rohan S** joins as **`EMP-0020`** (`rohan.s@candidate.medaxisdemo.example`), bringing the total workforce to **20 employees**.*

---

## 4. Recruitment Pipeline Reference

- **Job Openings:**
  - `JO_10001` — **Medical Coder** (`Medical Coding`, 5 openings, Chennai)
  - `JO_10002` — **QA Analyst** (`Quality Assurance`, 2 openings, Chennai)
- **Candidates:**
  1. **Rohan S** — `Medical Coder` — Offer accepted (`OFR_1001`); converts to `EMP-0020` during joining/onboarding workflow.
  2. **Aishwarya M** — `Medical Coder` — Offer issued (`OFR_1002`), stage `Offered`, awaiting candidate acceptance & joining.
  3. **David P** — `QA Analyst` — Technical interview completed with QA Manager; stage `Rejected`.
  4. **Kavitha R** — `Medical Coder` — HR screening in progress; stage `Screening`.

---

## 5. Seed, Verify & Safe Refresh Commands

> **Security Note:** Never commit or store plaintext passwords in source code, `.env`, or documentation. Passwords are initialized only locally via environment variable, `--password`, or Django activation tokens.

### Seed / Re-seed Idempotently
```powershell
# With activation tokens only (no password set in CLI):
backend\.venv\Scripts\python.exe backend\manage.py seed_medaxis_demo

# Or initialize local development logins via environment variable (PowerShell):
$env:MEDAXIS_DEMO_PASSWORD = "<your-local-dev-password>"
backend\.venv\Scripts\python.exe backend\manage.py seed_medaxis_demo
```

### Verify MedAxis Records in PostgreSQL
```powershell
backend\.venv\Scripts\python.exe backend\manage.py shell -c "from apps.tenants.models import Tenant; from apps.employees.models import Employee; t = Tenant.objects.get(company_name='MedAxis Healthcare Solutions Pvt. Ltd.'); print(t.tenant_code, Employee.unscoped_objects.filter(tenant=t).count())"
```

### Safely Refresh MedAxis Demo State (MedAxis Only)
```powershell
# Reset mutable demo steps (reverts EMP-0020 Rohan S to Offer Accepted and resets Ajay's demo leave)
backend\.venv\Scripts\python.exe backend\manage.py refresh_medaxis_demo --pre-demo --confirm
```
