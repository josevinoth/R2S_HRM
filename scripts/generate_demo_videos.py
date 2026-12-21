"""
R2S HRMS Cloud — Automated Module Demo Video Generator

Uses Playwright (headless Edge/Chromium), edge-tts (Indian English Female
neural voice: en-IN-NeerjaNeural), and FFmpeg (imageio-ffmpeg) to record
synchronized 720p MP4 walkthroughs with realistic dummy values and upload them
directly into `frontend/public/demo-videos/` + `manifest.json`.

Usage:
  backend\\.venv\\Scripts\\python.exe scripts\\generate_demo_videos.py --module CORE_HR
  backend\\.venv\\Scripts\\python.exe scripts\\generate_demo_videos.py --changed
  backend\\.venv\\Scripts\\python.exe scripts\\generate_demo_videos.py --all
"""

import argparse
import asyncio
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import date, datetime, timezone as dt_timezone
from decimal import Decimal
from pathlib import Path

import edge_tts
import imageio_ffmpeg
from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
PUBLIC_VIDEO_DIR = REPO_ROOT / "frontend" / "public" / "demo-videos"
MANIFEST_PATH = PUBLIC_VIDEO_DIR / "manifest.json"

VOICE_NAME = "en-GB-SoniaNeural"
VOICE_DISPLAY = "British English Female (en-GB-SoniaNeural)"
FRONTEND_URL = os.environ.get("R2S_DEMO_FRONTEND_URL", "http://localhost:5173")

sys.path.insert(0, str(BACKEND_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
import django

django.setup()

from django.db import transaction
from apps.accounts.models import TenantMembership, User
from apps.audit.models import AuditLog
from apps.employees.models import Department, Designation, Employee
from apps.permissions.services import seed_rbac_defaults
from apps.subscriptions.models import Invoice, Subscription, SubscriptionPlan
from apps.tenants.models import Branch, Tenant
from apps.tenants.services import TenantRegistrationService
from common.tenant_context import platform_unscoped_context, tenant_context


MODULE_DEFINITIONS = [
    {
        "module_code": "CORE_HR",
        "slug": "core-hr",
        "title": "Core HR & Employee Directory",
        "subtitle": "Departments, Designations, Add Employee, Onboarding & Org Chart",
        "source_files": [
            "frontend/src/pages/company/OrganizationSetupPage.tsx",
            "frontend/src/pages/company/EmployeeDirectoryPage.tsx",
            "frontend/src/pages/company/EmployeeProfilePage.tsx",
            "frontend/src/pages/company/OrgChartPage.tsx",
            "backend/apps/employees/views.py",
            "backend/apps/employees/models.py",
        ],
    },
    {
        "module_code": "ATTENDANCE",
        "slug": "attendance",
        "title": "Attendance, Shifts & Timesheets",
        "subtitle": "Web Punch, Shift Roster, Holidays, Regularization & Timesheets",
        "source_files": [
            "frontend/src/pages/company/AttendanceDashboardPage.tsx",
            "frontend/src/pages/company/TimesheetsPage.tsx",
            "frontend/src/pages/company/ShiftsPage.tsx",
            "frontend/src/pages/company/ShiftRosterPage.tsx",
            "backend/apps/attendance/views.py",
        ],
    },
    {
        "module_code": "LEAVE",
        "slug": "leave",
        "title": "Leave & Comp-Off Management",
        "subtitle": "Leave Types, Quotas, Leave Requests & Comp-Off Approvals",
        "source_files": [
            "frontend/src/pages/company/LeaveManagementPage.tsx",
            "backend/apps/leaves/views.py",
        ],
    },
    {
        "module_code": "PAYROLL",
        "slug": "payroll",
        "title": "Indian Payroll, Statutory & Loans",
        "subtitle": "Salary CTC, PF/ESI/PT/TDS, Loans & Printable Payslips",
        "source_files": [
            "frontend/src/pages/company/PayrollDashboardPage.tsx",
            "frontend/src/pages/company/EmployeeCompensationPage.tsx",
            "frontend/src/pages/company/LoansAdvancesPage.tsx",
            "backend/apps/payroll/views.py",
        ],
    },
    {
        "module_code": "RECRUITMENT",
        "slug": "recruitment",
        "title": "Recruitment & Applicant Tracking",
        "subtitle": "Job Openings (JO_10000+ID), Candidates, Directory Panels & Conversion",
        "source_files": [
            "frontend/src/pages/company/JobOpeningsPage.tsx",
            "frontend/src/pages/company/RecruitmentPage.tsx",
            "backend/apps/operations/views.py",
        ],
    },
    {
        "module_code": "PERFORMANCE",
        "slug": "performance",
        "title": "Performance & OKRs",
        "subtitle": "Appraisal Cycles, Employee Goals & Manager Reviews",
        "source_files": ["frontend/src/pages/company/PerformancePage.tsx"],
    },
    {
        "module_code": "EXPENSES",
        "slug": "expenses",
        "title": "Expenses & Reimbursements",
        "subtitle": "Claims, Receipts, Finance Approvals & Settlement",
        "source_files": ["frontend/src/pages/company/ExpensesPage.tsx"],
    },
    {
        "module_code": "ASSETS",
        "slug": "assets",
        "title": "Assets & IT Allocation",
        "subtitle": "Asset Inventory, Employee Assignment & Return Clearances",
        "source_files": ["frontend/src/pages/company/AssetsPage.tsx"],
    },
    {
        "module_code": "OFFBOARDING",
        "slug": "offboarding",
        "title": "Offboarding & F&F Settlement",
        "subtitle": "Resignation Workflow, Asset Clearances, Gratuity & Exit",
        "source_files": ["frontend/src/pages/company/ExitOffboardingPage.tsx"],
    },
    {
        "module_code": "LEARNING",
        "slug": "learning",
        "title": "Learning & Certifications (LMS)",
        "subtitle": "Mandatory Courses, Enrollment, Progress & Certificates",
        "source_files": ["frontend/src/pages/company/TrainingLmsPage.tsx"],
    },
    {
        "module_code": "REPORTS",
        "slug": "reports",
        "title": "HR Analytics & Reports",
        "subtitle": "Headcount Trends, Department Breakdown & Exportable CSV Reports",
        "source_files": ["frontend/src/pages/company/HRReportsPage.tsx"],
    },
    {
        "module_code": "ADMIN",
        "slug": "admin",
        "title": "Company Admin & Workflows",
        "subtitle": "Company Profile, Roles, User Access & Multi-Level Workflows",
        "source_files": [
            "frontend/src/pages/company/CompanyProfilePage.tsx",
            "frontend/src/pages/company/CompanyUsersPage.tsx",
            "frontend/src/pages/company/WorkflowsPage.tsx",
        ],
    },
]


def compute_module_source_hash(rel_paths: list[str]) -> str:
    h = hashlib.sha256()
    for rel in sorted(rel_paths):
        p = REPO_ROOT / rel
        h.update(rel.encode("utf-8"))
        if p.exists():
            h.update(p.read_bytes())
    return h.hexdigest()[:16]


def get_audio_duration_seconds(ffmpeg_exe: str, audio_path: Path) -> float:
    proc = subprocess.run(
        [ffmpeg_exe, "-i", str(audio_path)],
        capture_output=True,
        text=True,
    )
    match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr)
    if not match:
        return 4.0
    hrs, mins, secs = match.groups()
    return int(hrs) * 3600 + int(mins) * 60 + float(secs)


async def synthesize_voice_clips(clips: list[tuple[str, str, str]], out_dir: Path, ffmpeg_exe: str):
    """Synthesize `(step_title, caption_text, spoken_text)` via en-IN-NeerjaNeural."""
    synthesized = []
    for idx, (title, caption, spoken) in enumerate(clips):
        mp3_path = out_dir / f"narration_{idx:02d}.mp3"
        comm = edge_tts.Communicate(spoken, VOICE_NAME, rate="+3%")
        await comm.save(str(mp3_path))
        dur = get_audio_duration_seconds(ffmpeg_exe, mp3_path)
        synthesized.append({"title": title, "text": caption, "path": mp3_path, "duration": dur})
    return synthesized


CAPTION_INIT_SCRIPT = """
(() => {
  const render = () => {
    if (!document.body) return;
    let bar = document.getElementById('r2s-demo-caption');
    if (!bar) {
      bar = document.createElement('div');
      bar.id = 'r2s-demo-caption';
      bar.style.cssText = [
        'position: fixed',
        'left: 50%',
        'bottom: 16px',
        'transform: translateX(-50%)',
        'z-index: 99999',
        'max-width: 860px',
        'width: calc(100% - 48px)',
        'background: rgba(18, 45, 66, 0.94)',
        'color: #f8fafc',
        'border: 1.5px solid rgba(61, 210, 204, 0.78)',
        'border-radius: 12px',
        'padding: 10px 18px',
        'box-shadow: 0 10px 28px rgba(15, 23, 42, 0.35)',
        'font-family: Inter, Segoe UI, sans-serif',
        'pointer-events: none',
        'display: none',
      ].join(';');
      bar.innerHTML = '<div id="r2s-cap-title" style="font-size:11px;font-weight:700;letter-spacing:0.06em;text-transform:uppercase;color:#3DD2CC;margin-bottom:2px;"></div><div id="r2s-cap-text" style="font-size:13.5px;line-height:1.4;color:#f1f5f9;"></div>';
      document.body.appendChild(bar);
    }
    try {
      const saved = sessionStorage.getItem('__r2s_demo_caption');
      if (saved) {
        const { t, s } = JSON.parse(saved);
        document.getElementById('r2s-cap-title').textContent = t || '';
        document.getElementById('r2s-cap-text').textContent = s || '';
        bar.style.display = 'block';
      }
    } catch {}
  };
  window.__r2sSetCaption = (t, s) => {
    try { sessionStorage.setItem('__r2s_demo_caption', JSON.stringify({ t, s })); } catch {}
    render();
  };
  document.addEventListener('DOMContentLoaded', render);
  setInterval(render, 250);
})();
"""


def update_caption(page, title: str, text: str):
    page.evaluate(
        """([t, s]) => {
            if (window.__r2sSetCaption) window.__r2sSetCaption(t, s);
        }""",
        [title, text],
    )


def create_ephemeral_demo_tenant():
    seed_rbac_defaults()
    suffix = uuid.uuid4().hex[:6]
    sa = User.objects.filter(is_super_admin=True).first()
    plan = SubscriptionPlan.objects.filter(plan_code="ENTERPRISE", is_active=True).first()
    if not plan:
        plan = SubscriptionPlan.objects.create(
            plan_name="R2S Demo Enterprise",
            plan_code=f"DEMO_{suffix.upper()}",
            monthly_price_per_employee=Decimal("175.00"),
            annual_price_per_employee=Decimal("150.00"),
            minimum_employee_count=10,
            maximum_employee_count=5000,
            enabled_modules=[
                "CORE_HR", "ATTENDANCE", "LEAVE", "PAYROLL", "DOCUMENTS",
                "RECRUITMENT", "PERFORMANCE", "EXPENSES", "REPORTS",
                "ASSETS", "OFFBOARDING", "LEARNING",
            ],
        )

    admin_email = f"demo_{suffix}@orionlabs.in"
    admin_pwd = "DemoGuide@2026!"
    reg = TenantRegistrationService.register_customer(
        company_data={
            "company_name": f"Orion Cloud Labs ({suffix})",
            "company_email": f"hr_{suffix}@orionlabs.in",
            "company_phone": "+91 98201 44550",
            "city": "Bengaluru",
            "state": "Karnataka",
            "country": "India",
        },
        admin_data={
            "first_name": "Ananya",
            "last_name": "Deshmukh",
            "email": admin_email,
            "phone": "+91 98201 44550",
            "password": admin_pwd,
        },
        plan_id=plan.id,
        employee_limit=250,
        activate_immediately=True,
        performed_by=sa,
    )
    tenant = reg["tenant"]
    with tenant_context(tenant.id):
        Branch.objects.get_or_create(
            tenant=tenant, name="Bengaluru HQ", code="BLR-HQ", defaults={"is_head_office": True}
        )
        dept = Department.objects.create(tenant=tenant, name="Product Engineering", code="DEP_0001")
        desig = Designation.objects.create(tenant=tenant, title="Engineering Manager", code="DES_0001", level="M2")
        Employee.objects.create(
            tenant=tenant,
            employee_code="EMP-0101",
            first_name="Rohan",
            last_name="Verma",
            email=f"rohan_{suffix}@orionlabs.in",
            phone="+91 98111 22334",
            department=dept,
            designation=desig,
            employment_status=Employee.EmploymentStatus.ACTIVE,
            employment_type=Employee.EmploymentType.FULL_TIME,
            date_of_joining=date(2025, 4, 1),
        )
    return {"tenant": tenant, "email": admin_email, "password": admin_pwd}


def cleanup_ephemeral_demo_tenant(tenant_id: int, email: str):
    with platform_unscoped_context():
        AuditLog.objects.filter(tenant_id=tenant_id).delete()
        Invoice.objects.filter(tenant_id=tenant_id).delete()
        Subscription.objects.filter(tenant_id=tenant_id).delete()
        Employee.unscoped_objects.filter(tenant_id=tenant_id).delete()
        Department.unscoped_objects.filter(tenant_id=tenant_id).delete()
        Designation.unscoped_objects.filter(tenant_id=tenant_id).delete()
        Branch.unscoped_objects.filter(tenant_id=tenant_id).delete()
        TenantMembership.objects.filter(tenant_id=tenant_id).delete()
        Tenant.objects.filter(pk=tenant_id).delete()
        User.objects.filter(email=email).delete()


def run_step(page, clip_info, start_origin: float, timeline: list, action_fn):
    t_start = max(0.0, time.monotonic() - start_origin)
    timeline.append(
        {
            "time_seconds": round(t_start, 2),
            "label": clip_info["title"],
            "path": str(clip_info["path"]),
            "duration": clip_info["duration"],
        }
    )
    update_caption(page, clip_info["title"], clip_info["text"])
    action_start = time.monotonic()
    action_fn(page)
    elapsed = time.monotonic() - action_start
    remaining = (clip_info["duration"] + 0.7) - elapsed
    if remaining > 0:
        page.wait_for_timeout(int(remaining * 1000))


def record_core_hr(ctx: dict, ffmpeg_exe: str, out_mp4: Path) -> dict:
    """Record Module 1: Core HR & Employee Directory with fluent Indian female narration."""
    clips_script = [
        (
            "Sign In & Company Overview",
            "Sign in with your company credentials to view live headcount and workspace activity.",
            "Hello, and welcome to R two S HRMS. Once you sign in with your work email, your company dashboard immediately shows live employee counts and recent activity.",
        ),
        (
            "Setting Up Departments",
            "Create departments easily — unique organization codes are generated automatically.",
            "Let's set up your organization structure first. Under Departments and Roles, simply type the department name and save — the system automatically assigns a unique code for you.",
        ),
        (
            "Adding Job Designations",
            "Add designations and grade levels — codes are generated automatically without manual entry.",
            "Adding job roles works the same way. Just enter the designation title and grade level, and your code is created right away.",
        ),
        (
            "Onboarding a New Employee",
            "Assign department, role, manager, and enter a unique mobile number with country code.",
            "Now let's bring a new team member on board. In the Employee Directory, click Add Employee, fill in their name and work email, link their department, role, and reporting manager, and enter a unique mobile number before saving.",
        ),
        (
            "Onboarding Checklist & Org Chart",
            "Track onboarding tasks inside the employee profile and view reporting lines in the Org Chart.",
            "From the directory, you can open any employee's profile to check off their onboarding tasks, and switch to the Organization Chart to see how your teams connect.",
        ),
    ]

    with tempfile.TemporaryDirectory() as tmpdir_str:
        tmpdir = Path(tmpdir_str)
        synthesized = asyncio.run(synthesize_voice_clips(clips_script, tmpdir, ffmpeg_exe))
        timeline = []
        video_temp_dir = tmpdir / "video"
        video_temp_dir.mkdir()

        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge", headless=True)
            context = browser.new_context(
                viewport={"width": 1280, "height": 720},
                record_video_dir=str(video_temp_dir),
                record_video_size={"width": 1280, "height": 720},
            )
            context.add_init_script(CAPTION_INIT_SCRIPT)
            page = context.new_page()
            page.goto(f"{FRONTEND_URL}/login", wait_until="networkidle")
            record_origin = time.monotonic()

            # Step 1: Login & Dashboard
            def step_1(pg):
                pg.fill('input[type="email"]', ctx["email"])
                pg.fill('input[type="password"]', ctx["password"])
                pg.wait_for_timeout(450)
                pg.click('button[type="submit"]')
                pg.wait_for_url("**/company/dashboard", timeout=15000)
                pg.wait_for_timeout(1200)

            run_step(page, synthesized[0], record_origin, timeline, step_1)

            # Step 2: Organization Setup — Add Department via SPA sidebar click
            def step_2(pg):
                pg.locator("aside.r2s-sidebar").hover()
                pg.wait_for_timeout(300)
                pg.locator('a[href="/company/organization"]').click()
                pg.wait_for_url("**/company/organization", timeout=10000)
                pg.wait_for_timeout(600)
                dept_input = pg.locator('input[placeholder*="Engineering"]')
                dept_input.click()
                dept_input.type("Finance & Operations", delay=40)
                pg.locator("form").nth(0).locator('button[type="submit"]').click()
                pg.wait_for_timeout(1200)

            run_step(page, synthesized[1], record_origin, timeline, step_2)

            # Step 3: Add Designation
            def step_3(pg):
                title_input = pg.locator('input[placeholder="Title"]')
                title_input.click()
                title_input.type("Senior Cloud Architect", delay=40)
                level_input = pg.locator('input[placeholder="Level"]')
                level_input.type("L4", delay=40)
                pg.locator("form").nth(1).locator('button[type="submit"]').click()
                pg.wait_for_timeout(1200)

            run_step(page, synthesized[2], record_origin, timeline, step_3)

            # Step 4: Employee Directory — Add Employee via SPA sidebar click
            def step_4(pg):
                pg.locator("aside.r2s-sidebar").hover()
                pg.wait_for_timeout(250)
                pg.locator('a[href="/company/employees"]').click()
                pg.wait_for_url("**/company/employees", timeout=10000)
                pg.wait_for_timeout(600)
                pg.get_by_role("button", name="Add Employee").click()
                pg.wait_for_timeout(400)
                form = pg.locator("form").first
                inputs = form.locator("input")
                inputs.nth(0).fill("EMP-0102")
                inputs.nth(1).type("Aarav", delay=40)
                inputs.nth(2).type("Kulkarni", delay=40)
                inputs.nth(3).type("aarav.kulkarni@orionlabs.in", delay=25)
                selects = form.locator("select")
                selects.nth(0).select_option(label="Finance & Operations")
                selects.nth(1).select_option(label="Senior Cloud Architect")
                selects.nth(2).select_option(index=1)
                pg.locator('input[placeholder="98765 43210"]').type("9820144550", delay=35)
                pg.wait_for_timeout(400)
                pg.get_by_role("button", name="Save Employee").click()
                pg.wait_for_timeout(1500)

            run_step(page, synthesized[3], record_origin, timeline, step_4)

            # Step 5: Open Employee Profile Onboarding Tab & Org Chart via SPA navigation
            def step_5(pg):
                pg.get_by_role("link", name="Aarav Kulkarni").first.click()
                pg.wait_for_url("**/company/employees/*", timeout=10000)
                pg.wait_for_timeout(1000)
                onb_btn = pg.locator("button.nav-link", has_text="Onboarding").first
                if onb_btn.count() > 0:
                    onb_btn.click()
                    pg.wait_for_timeout(1000)
                    chk = pg.locator('input[type="checkbox"]').first
                    if chk.count() > 0:
                        chk.click()
                        pg.wait_for_timeout(900)
                pg.locator("aside.r2s-sidebar").hover()
                pg.wait_for_timeout(250)
                pg.locator('a[href="/company/org-chart"]').click()
                pg.wait_for_url("**/company/org-chart", timeout=10000)
                pg.wait_for_timeout(1800)

            run_step(page, synthesized[4], record_origin, timeline, step_5)

            raw_video_path = Path(page.video.path())
            context.close()
            browser.close()

        # Mux raw WebM video + delayed audio clips into crisp H.264 MP4
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        cmd = [ffmpeg_exe, "-y", "-i", str(raw_video_path)]
        filter_parts = []
        mix_labels = []
        for idx, item in enumerate(timeline):
            cmd.extend(["-i", item["path"]])
            delay_ms = int(item["time_seconds"] * 1000)
            lbl = f"a{idx}"
            filter_parts.append(f"[{idx + 1}:a]adelay={delay_ms}|{delay_ms}[{lbl}]")
            mix_labels.append(f"[{lbl}]")

        filter_complex = ";".join(filter_parts) + f";{''.join(mix_labels)}amix=inputs={len(timeline)}:normalize=0[aout]"
        cmd.extend(
            [
                "-filter_complex",
                filter_complex,
                "-map",
                "0:v",
                "-map",
                "[aout]",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "22",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                "-movflags",
                "+faststart",
                "-shortest",
                str(out_mp4),
            ]
        )
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"FFmpeg mux failed:\n{res.stderr}")

        total_dur = get_audio_duration_seconds(ffmpeg_exe, out_mp4)
        chapters = [
            {"time_seconds": item["time_seconds"], "label": item["label"]}
            for item in timeline
        ]
        return {"duration_seconds": round(total_dur, 1), "chapters": chapters}


RECORDERS = {
    "CORE_HR": record_core_hr,
}


def load_manifest() -> dict:
    if MANIFEST_PATH.exists():
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return {"videos": []}


def save_manifest(manifest: dict):
    PUBLIC_VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def generate_for_module(mod_def: dict, manifest: dict):
    code = mod_def["module_code"]
    recorder = RECORDERS.get(code)
    if not recorder:
        print(f"[SKIP] Recorder not yet implemented for module {code}")
        return

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    out_mp4 = PUBLIC_VIDEO_DIR / f"{mod_def['slug']}.mp4"
    print(f"[REC] Starting demo recording for {code} using {VOICE_NAME}...")
    # Clean up any leftover Orion Cloud Labs demo tenant before creating fresh one
    for old_t in Tenant.objects.filter(company_name__startswith="Orion Cloud Labs"):
        cleanup_ephemeral_demo_tenant(old_t.id, old_t.company_email.replace("hr_", "demo_"))
    ctx = None
    try:
        ctx = create_ephemeral_demo_tenant()
        meta = recorder(ctx, ffmpeg_exe, out_mp4)
    finally:
        if ctx is not None:
            cleanup_ephemeral_demo_tenant(ctx["tenant"].id, ctx["email"])
            print(f"[CLEAN] Removed ephemeral demo tenant {ctx['tenant'].tenant_code}")

    entry = {
        "module_code": code,
        "title": mod_def["title"],
        "subtitle": mod_def["subtitle"],
        "status": "ready",
        "video_url": f"/demo-videos/{mod_def['slug']}.mp4",
        "duration_seconds": meta["duration_seconds"],
        "voice": VOICE_DISPLAY,
        "source_hash": compute_module_source_hash(mod_def["source_files"]),
        "updated_at": datetime.now(dt_timezone.utc).isoformat(),
        "chapters": meta["chapters"],
    }

    existing = {v["module_code"]: v for v in manifest.get("videos", [])}
    existing[code] = entry
    ordered = [existing.get(m["module_code"], {
        "module_code": m["module_code"],
        "title": m["title"],
        "subtitle": m["subtitle"],
        "status": "pending",
    }) for m in MODULE_DEFINITIONS]
    manifest["videos"] = ordered
    save_manifest(manifest)
    print(f"[DONE] Published {out_mp4} ({entry['duration_seconds']}s)")


def main():
    parser = argparse.ArgumentParser(description="Generate R2S HRMS Cloud demo videos.")
    parser.add_argument("--module", help="Module code to record (e.g. CORE_HR)")
    parser.add_argument("--all", action="store_true", help="Record all implemented modules")
    parser.add_argument("--changed", action="store_true", help="Re-record only modules whose source files changed")
    parser.add_argument("--list", action="store_true", help="List available module definitions")
    args = parser.parse_args()

    if args.list:
        for m in MODULE_DEFINITIONS:
            ready = "implemented" if m["module_code"] in RECORDERS else "planned"
            print(f"{m['module_code']:14s} [{ready}] - {m['title']}")
        return

    manifest = load_manifest()
    by_code = {v["module_code"]: v for v in manifest.get("videos", [])}

    if args.module:
        code = args.module.upper()
        mod_def = next((m for m in MODULE_DEFINITIONS if m["module_code"] == code), None)
        if not mod_def:
            raise SystemExit(f"Unknown module code: {code}")
        generate_for_module(mod_def, manifest)
    elif args.changed:
        for m in MODULE_DEFINITIONS:
            if m["module_code"] not in RECORDERS:
                continue
            cur_hash = compute_module_source_hash(m["source_files"])
            old_hash = by_code.get(m["module_code"], {}).get("source_hash")
            if cur_hash != old_hash:
                print(f"[CHANGED] {m['module_code']} source changed ({old_hash} -> {cur_hash})")
                generate_for_module(m, manifest)
            else:
                print(f"[OK] {m['module_code']} video is up to date.")
    elif args.all:
        for m in MODULE_DEFINITIONS:
            if m["module_code"] in RECORDERS:
                generate_for_module(m, manifest)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
