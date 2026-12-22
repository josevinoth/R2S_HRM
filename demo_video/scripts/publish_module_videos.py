"""
Publish individual modulewise Full HD (1920x1080 @ 30 FPS) demo videos with
British-International Female narration (en-GB-SoniaNeural) and soft corporate
background music directly into `frontend/public/demo-videos/` for the
Help & Learning -> Module Demo Videos portal.

Reuses already-captured raw recordings & voice-over clips from `demo_video/`
for standalone modules, and records dedicated individual walkthroughs for
Expenses, Assets, Learning (LMS), and Offboarding against an ephemeral demo
tenant that is deleted cleanly afterward.
"""

import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone as dt_timezone
from pathlib import Path

import edge_tts
import imageio_ffmpeg
from playwright.sync_api import sync_playwright

SCRIPT_DIR = Path(__file__).resolve().parent
DEMO_ROOT = SCRIPT_DIR.parent
REPO_ROOT = DEMO_ROOT.parent
PUBLIC_VIDEO_DIR = REPO_ROOT / "frontend" / "public" / "demo-videos"
REC_DIR = DEMO_ROOT / "recordings"
AUDIO_DIR = DEMO_ROOT / "audio"
ASSETS_DIR = DEMO_ROOT / "assets"
FINAL_DIR = DEMO_ROOT / "final"

sys.path.insert(0, str(SCRIPT_DIR))
from narration_scripts import BRAND_NAME, BRAND_SPOKEN
from produce_full_demo import (
    FRONTEND_URL,
    OVERLAY_INIT_JS,
    cleanup_demo_tenant,
    get_duration,
    nav_sidebar,
    set_caption,
    setup_isolated_demo_tenant,
    slow_type,
)

TTS_VOICE = os.environ.get("HR_TTS_VOICE", "en-GB-SoniaNeural")
TTS_RATE = os.environ.get("HR_TTS_RATE", "-4%")


def mux_single_module(ffmpeg_exe: str, webm_path: Path, audio_path: Path, bgm_path: Path, out_mp4: Path, target_dur: float):
    raw_dur = get_duration(ffmpeg_exe, webm_path)
    extra_pad = max(0.0, target_dur - raw_dur)
    vf = "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30"
    if extra_pad > 0.05:
        vf += f",tpad=stop_mode=clone:stop_duration={extra_pad:.3f}"

    cmd = [
        ffmpeg_exe, "-y",
        "-i", str(webm_path),
        "-i", str(audio_path),
        "-i", str(bgm_path),
        "-filter_complex",
        (
            f"[1:a]adelay=600|600,volume=1.35[nar];"
            f"[2:a]atrim=0:{target_dur:.2f},volume=0.07[bgm];"
            f"[nar][bgm]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[aout]"
        ),
        "-vf", vf,
        "-t", f"{target_dur:.3f}",
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg mux failed for {out_mp4.name}:\n{res.stderr}")


def concat_two_videos(ffmpeg_exe: str, mp4_a: Path, mp4_b: Path, out_mp4: Path):
    list_file = REC_DIR / "_tmp_concat_core.txt"
    list_file.write_text(f"file '{mp4_a.as_posix()}'\nfile '{mp4_b.as_posix()}'\n", encoding="utf-8")
    subprocess.run(
        [ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(list_file), "-c", "copy", "-movflags", "+faststart", str(out_mp4)],
        capture_output=True,
        check=True,
    )
    list_file.unlink(missing_ok=True)


async def synth_clips(items: dict):
    for key, text in items.items():
        mp3 = AUDIO_DIR / f"mod_{key}.mp3"
        comm = edge_tts.Communicate(text, TTS_VOICE, rate=TTS_RATE)
        await comm.save(str(mp3))


def record_extra_modules(ffmpeg_exe: str, bgm_path: Path):
    extra_scripts = {
        "expenses": (
            "Expenses & Reimbursements",
            "Select employee, enter travel/meal claim amount & category, submit, and approve reimbursement",
            (
                "Welcome to the Expenses and Reimbursements module. "
                "To file a claim, select the employee, enter a clear expense title, choose the category such as travel, meals, or equipment, pick the expense date, and enter the claim amount before clicking Submit Expense Claim. "
                "Pending claims appear immediately in the table below, where authorised finance reviewers verify amounts and click Approve or Mark Reimbursed in one click."
            ),
        ),
        "assets": (
            "Assets & IT Allocation",
            "Enter asset tag, name, category, Make, Model, Serial #, and cost, then assign directly to an employee",
            (
                "Let us look at Assets and I T Allocation. "
                "To register company hardware, enter the unique asset tag, asset name, category, manufacturer make, exact model, serial number, and purchase cost, then click Add Asset. "
                "Once saved in the inventory table, select an employee from the dropdown and click Assign so the equipment stays tracked until offboarding clearance."
            ),
        ),
        "offboarding": (
            "Offboarding & F&F Settlement",
            "Select exiting employee, enter resignation date, last working day, reason, and process F&F settlement",
            (
                "The Offboarding module brings structure and compliance to employee exits. "
                "Select the exiting employee, confirm the resignation date and last working day, enter the exit reason, and click Submit Exit. "
                "The platform checks for any pending company assets first, then calculates leave encashment, gratuity, and full-and-final settlement cleanly in one step."
            ),
        ),
        "learning": (
            "Learning & Certifications (LMS)",
            "Enter course code, title, category, mode, hours & certification, enroll staff, and issue certificates",
            (
                "With the Learning Management module, H R enters a course code, title, category, delivery mode, instructor name, duration hours, and optional certification title before clicking Create Course. "
                "Switching to Enrollments and Certificates lets administrators assign the course to specific employees with due dates and update completion progress to issue certificates automatically."
            ),
        ),
    }

    asyncio.run(synth_clips({k: v[2] for k, v in extra_scripts.items()}))

    from apps.tenants.models import Tenant
    from apps.accounts.models import User

    for old_t in Tenant.objects.filter(company_name__startswith="Northstar Dynamics Pvt Ltd"):
        cleanup_demo_tenant(old_t.id, [])
    User.objects.filter(email__endswith="@northstardemo.example").delete()

    demo = setup_isolated_demo_tenant()
    print(f"[EXTRA REC] Provisioned {demo['tenant'].tenant_code}")

    route_map = {
        "expenses": "/company/expenses",
        "assets": "/company/assets",
        "offboarding": "/company/offboarding",
        "learning": "/company/training",
    }

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge", headless=True)
            login_ctx = browser.new_context(viewport={"width": 1920, "height": 1080})
            lp = login_ctx.new_page()
            lp.goto(f"{FRONTEND_URL}/login", wait_until="networkidle")
            lp.fill('input[type="email"]', demo["admin_email"])
            lp.fill('input[type="password"]', demo["admin_pwd"])
            lp.click('button[type="submit"]')
            lp.wait_for_url("**/company/dashboard", timeout=15000)
            state = login_ctx.storage_state()
            login_ctx.close()

            for key, (title, sub, _) in extra_scripts.items():
                mp3 = AUDIO_DIR / f"mod_{key}.mp3"
                dur = get_duration(ffmpeg_exe, mp3) + 1.6
                tmp_dir = REC_DIR / f"_tmp_mod_{key}"
                if tmp_dir.exists():
                    shutil.rmtree(tmp_dir)
                tmp_dir.mkdir(parents=True)

                ctx = browser.new_context(
                    viewport={"width": 1920, "height": 1080},
                    storage_state=state,
                    record_video_dir=str(tmp_dir),
                    record_video_size={"width": 1920, "height": 1080},
                )
                ctx.add_init_script(OVERLAY_INIT_JS)
                pg = ctx.new_page()
                t0 = time.monotonic()
                pg.goto(f"{FRONTEND_URL}{route_map[key]}", wait_until="networkidle")
                set_caption(pg, title, sub, True)
                pg.wait_for_timeout(700)

                if key == "expenses":
                    f = pg.locator("form").first
                    if f.locator("select").first.locator("option").count() > 1:
                        f.locator("select").first.select_option(index=1)
                    slow_type(f.locator('input[placeholder*="Expense Title"]'), "Client UX Discovery Lunch")
                    f.locator("select").nth(1).select_option("Meals")
                    slow_type(f.locator('input[placeholder*="Amount"]'), "4250.00")
                    f.locator('button[type="submit"]').click()
                    pg.wait_for_timeout(1200)
                    app_btn = pg.get_by_role("button", name="Approve").first
                    if app_btn.count() > 0:
                        app_btn.click()
                        pg.wait_for_timeout(1200)
                elif key == "assets":
                    f = pg.locator("form").first
                    slow_type(f.locator('input[placeholder="AST-01"]'), "IT-MON-204")
                    slow_type(f.locator('input[placeholder="MacBook Pro"]'), "UltraSharp 27 4K Monitor")
                    f.locator("select").first.select_option("Monitor")
                    slow_type(f.locator('input[placeholder*="Apple"]'), "Dell")
                    slow_type(f.locator('input[placeholder*="Latitude"]'), "U2723QE")
                    slow_type(f.locator('input[placeholder="Serial Number"]'), "DL-MON-8821")
                    slow_type(f.locator('input[placeholder="0.00"]'), "48500.00")
                    f.locator('button[type="submit"]').click()
                    pg.wait_for_timeout(1400)
                    ass_btn = pg.get_by_role("button", name="Assign").first
                    if ass_btn.count() > 0:
                        ass_btn.click()
                        pg.wait_for_timeout(1200)
                elif key == "offboarding":
                    f = pg.locator("form").first
                    if f.locator("select").first.locator("option").count() > 2:
                        f.locator("select").first.select_option(index=2)
                    slow_type(f.locator("input").nth(2), "Relocating overseas for higher studies")
                    f.locator('button[type="submit"]').click()
                    pg.wait_for_timeout(1400)
                    stl = pg.get_by_role("button", name="Settle").first
                    if stl.count() > 0:
                        stl.click()
                        pg.wait_for_timeout(1400)
                elif key == "learning":
                    f = pg.locator("form").first
                    slow_type(f.locator('input[placeholder="Code *"]'), "LMS-POSH-01")
                    slow_type(f.locator('input[placeholder="Course Title *"]'), "POSH Workplace Conduct")
                    f.locator("select").nth(0).select_option("Compliance")
                    f.locator("select").nth(1).select_option("Instructor-Led")
                    slow_type(f.locator('input[placeholder="Instructor"]'), "Ananya Nair")
                    slow_type(f.locator('input[placeholder*="Certification Name"]'), "POSH Certified 2026")
                    f.locator('#mandatoryCheck').check()
                    slow_type(f.locator('textarea'), "Mandatory annual workplace conduct and safety training.")
                    f.locator('button[type="submit"]').click()
                    pg.wait_for_timeout(1300)
                    pg.locator("button.nav-link", has_text="Enrollments").first.click()
                    pg.wait_for_timeout(1200)
                    ef = pg.locator("form").first
                    if ef.locator("select").count() >= 2:
                        if ef.locator("select").nth(0).locator("option").count() > 1:
                            ef.locator("select").nth(0).select_option(index=1)
                        if ef.locator("select").nth(1).locator("option").count() > 1:
                            ef.locator("select").nth(1).select_option(index=1)
                        ef.locator('button[type="submit"]').click()
                        pg.wait_for_timeout(1300)

                elapsed = time.monotonic() - t0
                if elapsed < dur:
                    pg.wait_for_timeout(int((dur - elapsed) * 1000))
                raw = Path(pg.video.path())
                ctx.close()

                raw_dst = REC_DIR / f"raw_mod_{key}.webm"
                shutil.copy2(raw, raw_dst)
                shutil.rmtree(tmp_dir, ignore_errors=True)
                actual_dur = max(dur, get_duration(ffmpeg_exe, raw_dst) + 0.35)
                out_mp4 = PUBLIC_VIDEO_DIR / f"{key}.mp4"
                mux_single_module(ffmpeg_exe, raw_dst, mp3, bgm_path, out_mp4, actual_dur)
                print(f"[PUBLISHED] {out_mp4.name} ({actual_dur:.1f}s)")

            browser.close()
    finally:
        cleanup_demo_tenant(demo["tenant"].id, [demo["admin_email"], demo["ess_email"]])
        print(f"[CLEAN] Removed demo tenant {demo['tenant'].tenant_code}")


def main():
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    PUBLIC_VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    bgm_path = ASSETS_DIR / "corporate_bgm.mp3"

    # 1. Copy Full Product Walkthrough MP4 into Help & Learning too
    full_src = FINAL_DIR / f"{BRAND_NAME.lower()}_hr_product_demo.mp4"
    full_dst = PUBLIC_VIDEO_DIR / "full-product-tour.mp4"
    if full_src.exists():
        shutil.copy2(full_src, full_dst)
        print(f"[COPIED] {full_dst.name}")

    # 2. Mux standalone modules from existing recordings & narration clips
    audio_meta = {s["id"]: s for s in json.loads((AUDIO_DIR / "audio_manifest.json").read_text(encoding="utf-8"))["scenes"]}

    def build_from_scene(sid: str, slug: str, out_slug: str):
        raw_webm = REC_DIR / f"raw_{sid}_{slug}.webm"
        mp3 = AUDIO_DIR / audio_meta[sid]["audio_file"]
        dur = max(audio_meta[sid]["duration_seconds"] + 1.6, get_duration(ffmpeg_exe, raw_webm) + 0.35)
        out_mp4 = PUBLIC_VIDEO_DIR / f"{out_slug}.mp4"
        mux_single_module(ffmpeg_exe, raw_webm, mp3, bgm_path, out_mp4, dur)
        print(f"[PUBLISHED] {out_mp4.name} ({dur:.1f}s)")
        return out_mp4

    # Core HR merges Organisation Management (03) + Employee Management (04)
    part_org = PUBLIC_VIDEO_DIR / "_tmp_org.mp4"
    part_emp = PUBLIC_VIDEO_DIR / "_tmp_emp.mp4"
    mux_single_module(
        ffmpeg_exe,
        REC_DIR / "raw_03_organisation_management.webm",
        AUDIO_DIR / audio_meta["03"]["audio_file"],
        bgm_path,
        part_org,
        max(audio_meta["03"]["duration_seconds"] + 1.6, get_duration(ffmpeg_exe, REC_DIR / "raw_03_organisation_management.webm") + 0.35),
    )
    mux_single_module(
        ffmpeg_exe,
        REC_DIR / "raw_04_employee_management.webm",
        AUDIO_DIR / audio_meta["04"]["audio_file"],
        bgm_path,
        part_emp,
        max(audio_meta["04"]["duration_seconds"] + 1.6, get_duration(ffmpeg_exe, REC_DIR / "raw_04_employee_management.webm") + 0.35),
    )
    concat_two_videos(ffmpeg_exe, part_org, part_emp, PUBLIC_VIDEO_DIR / "core-hr.mp4")
    part_org.unlink(missing_ok=True)
    part_emp.unlink(missing_ok=True)
    print("[PUBLISHED] core-hr.mp4")

    # Admin merges Dashboard (02) + RBAC/Workflows (13)
    part_dash = PUBLIC_VIDEO_DIR / "_tmp_dash.mp4"
    part_adm = PUBLIC_VIDEO_DIR / "_tmp_adm.mp4"
    mux_single_module(
        ffmpeg_exe,
        REC_DIR / "raw_02_company_dashboard.webm",
        AUDIO_DIR / audio_meta["02"]["audio_file"],
        bgm_path,
        part_dash,
        max(audio_meta["02"]["duration_seconds"] + 1.6, get_duration(ffmpeg_exe, REC_DIR / "raw_02_company_dashboard.webm") + 0.35),
    )
    mux_single_module(
        ffmpeg_exe,
        REC_DIR / "raw_13_admin_access_control.webm",
        AUDIO_DIR / audio_meta["13"]["audio_file"],
        bgm_path,
        part_adm,
        max(audio_meta["13"]["duration_seconds"] + 1.6, get_duration(ffmpeg_exe, REC_DIR / "raw_13_admin_access_control.webm") + 0.35),
    )
    concat_two_videos(ffmpeg_exe, part_dash, part_adm, PUBLIC_VIDEO_DIR / "admin.mp4")
    part_dash.unlink(missing_ok=True)
    part_adm.unlink(missing_ok=True)
    print("[PUBLISHED] admin.mp4")

    build_from_scene("05", "recruitment_onboarding", "recruitment")
    build_from_scene("06", "attendance_shifts", "attendance")
    build_from_scene("07", "leave_management", "leave")
    build_from_scene("08", "payroll_management", "payroll")
    build_from_scene("09", "employee_self_service", "ess")
    build_from_scene("10", "performance_management", "performance")
    build_from_scene("12", "reports_analytics", "reports")

    # 3. Record dedicated standalone videos for Expenses, Assets, Offboarding & Learning
    if "--skip-extra" not in sys.argv:
        record_extra_modules(ffmpeg_exe, bgm_path)

    # 4. Write updated manifest.json for Help & Learning -> Module Demo Videos
    now_iso = datetime.now(dt_timezone.utc).isoformat()
    catalog = [
        ("CORE_HR", "Core HR & Employee Directory", "Organisation Setup, Auto-Codes, Org Chart, Employee Master & Onboarding", "core-hr.mp4"),
        ("ATTENDANCE", "Attendance, Shifts & Timesheets", "Web Punch-In/Out, Shift Roster Grid, Holidays, Regularization & Timesheets", "attendance.mp4"),
        ("LEAVE", "Leave & Comp-Off Management", "Leave Types, Balances, Holiday/Weekend Exclusion, Approvals & Comp-Off Credits", "leave.mp4"),
        ("PAYROLL", "Indian Payroll, Statutory & Loans", "Effective-Dated PF/ESI/PT/TDS Rules, CTC, Loan EMI & A4 Payslips", "payroll.mp4"),
        ("RECRUITMENT", "Recruitment & Onboarding", "Job Openings (JO_10000+ID), Candidate Pipeline, Directory Panels & Conversion", "recruitment.mp4"),
        ("ESS", "Employee Self-Service & HR Letters", "Personal Profile, Attendance, Leaves, Published Payslips & Official HR Letters", "ess.mp4"),
        ("PERFORMANCE", "Performance & OKRs", "Appraisal Cycles, Weighted Employee Goals & Self/Manager Evaluations", "performance.mp4"),
        ("EXPENSES", "Expenses & Reimbursements", "Travel & Expense Claims, Receipt Uploads & Finance Approvals", "expenses.mp4"),
        ("ASSETS", "Assets & IT Allocation", "IT Asset Inventory, Employee Assignment & Clearance Lifecycle", "assets.mp4"),
        ("OFFBOARDING", "Offboarding & F&F Settlement", "Exit Workflow, Mandatory Asset Clearance Gate, Gratuity & F&F Settlement", "offboarding.mp4"),
        ("LEARNING", "Learning & Certifications (LMS)", "Mandatory Training Courses, Progress Tracking & Automated Certificates", "learning.mp4"),
        ("REPORTS", "Dashboard & HR Analytics (BI)", "7 BI Tabs: Live KPIs, Workforce, Attendance, Leave, INR Payroll, Recruitment & Exports", "reports.mp4"),
        ("ADMIN", "Company Admin, RBAC & Workflows", "Company Dashboard, User Accounts, Granular Roles & Multi-Level Workflows", "admin.mp4"),
        ("FULL_TOUR", f"Complete {BRAND_NAME} HR Walkthrough (Full Launch Video)", "Full end-to-end 1920x1080 product demonstration across all modules", "full-product-tour.mp4"),
    ]

    entries = []
    for code, title, sub, fname in catalog:
        fpath = PUBLIC_VIDEO_DIR / fname
        entries.append(
            {
                "module_code": code,
                "title": title,
                "subtitle": sub,
                "status": "ready" if fpath.exists() else "pending",
                "video_url": f"/demo-videos/{fname}" if fpath.exists() else None,
                "duration_seconds": round(get_duration(ffmpeg_exe, fpath), 1) if fpath.exists() else None,
                "updated_at": now_iso,
            }
        )

    manifest_path = PUBLIC_VIDEO_DIR / "manifest.json"
    manifest_path.write_text(json.dumps({"videos": entries}, indent=2), encoding="utf-8")
    print(f"[MANIFEST] Published {len(entries)} ready module videos -> {manifest_path}")


if __name__ == "__main__":
    main()
