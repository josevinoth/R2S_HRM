"""
Produce Full HD (1920x1080 @ 30 FPS) Demonstration Video for:
  1. Subscription Plans Overview (Starter, Growth, Enterprise pricing & modules)
  2. Public Self-Serve Company Registration (14-day trial & module selection)
  3. Account Login, Enabled/Locked Modules Preview & Subscription Details

Voice-over: British-International English Female (en-GB-SoniaNeural @ ~120 WPM)
Background Music: Soft corporate ambient instrumental (corporate_bgm.mp3)
"""

import asyncio
import json
import os
import shutil
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone as dt_timezone
from pathlib import Path

import edge_tts
import imageio_ffmpeg
from playwright.sync_api import sync_playwright

SCRIPT_DIR = Path(__file__).resolve().parent
DEMO_ROOT = SCRIPT_DIR.parent
REPO_ROOT = DEMO_ROOT.parent
BACKEND_DIR = REPO_ROOT / "backend"

AUDIO_DIR = DEMO_ROOT / "audio"
ASSETS_DIR = DEMO_ROOT / "assets"
REC_DIR = DEMO_ROOT / "recordings"
SHOT_DIR = DEMO_ROOT / "screenshots"
FINAL_DIR = DEMO_ROOT / "final"
PUBLIC_VIDEO_DIR = REPO_ROOT / "frontend" / "public" / "demo-videos"

FRONTEND_URL = os.environ.get("R2S_DEMO_FRONTEND_URL", "http://localhost:5173")
TTS_VOICE = os.environ.get("HR_TTS_VOICE", "en-GB-SoniaNeural")
TTS_RATE = os.environ.get("HR_TTS_RATE", "-4%")

sys.path.insert(0, str(SCRIPT_DIR))
from narration_scripts import BRAND_NAME, BRAND_SPOKEN
from produce_full_demo import (
    OVERLAY_INIT_JS,
    cleanup_demo_tenant,
    get_duration,
    nav_sidebar,
    set_caption,
    slow_type,
    write_brand_card_html,
)

sys.path.insert(0, str(BACKEND_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
import django

django.setup()

from rest_framework_simplejwt.tokens import RefreshToken
from apps.accounts.models import TenantMembership, User
from apps.tenants.models import Tenant


SECTIONS = [
    {
        "id": "ob01",
        "slug": "onboarding_intro_plans",
        "caption_title": "Subscription Plans & Pricing",
        "caption_text": "Starter (₹60/emp/mo), Growth (₹80/emp/mo) & Enterprise (₹100/emp/mo) with annual discounts & grouped modules",
        "narration": (
            f"Welcome to {BRAND_SPOKEN} H R from R two Tech Solutions. "
            "In this guide, we will walk through choosing a subscription plan, registering a company for a fourteen-day free trial, and signing in to your workspace. "
            f"Our platform offers three flexible per-employee plans designed for organisations of every size. "
            "First, the Starter plan at sixty rupees per employee monthly, or fifty rupees billed annually, supports ten to two hundred employees across Core H R, Attendance, and Leave. "
            "Second, the Growth plan at eighty rupees per employee monthly, or sixty rupees annually, scales up to two thousand employees and adds Indian Payroll, Documents, and H R Analytics. "
            "Third, the Enterprise plan at one hundred rupees per employee monthly, or eighty rupees annually, covers up to fifty thousand employees with thirty trial days and unlocks Recruitment, Performance, Expenses, Assets, Offboarding, and Learning."
        ),
    },
    {
        "id": "ob02",
        "slug": "onboarding_company_registration",
        "caption_title": "Company Registration (14-Day Free Trial)",
        "caption_text": "Unique company & email verification, interactive module selection, and instant trial workspace setup",
        "narration": (
            "Now let us register a new customer company on the public portal. "
            "Start by entering your unique company name, administrator name, business email address, and unique mobile number. "
            "Next, specify your planned employee count and set a strong password. "
            "Below the password field, select the H R modules you would like to test during your fourteen-day trial using quick presets such as Starter, H R plus Payroll, or individual module chips. "
            "Click Start Fourteen-Day Free Trial to provision your isolated workspace instantly. "
            "The confirmation card displays your generated tenant code, trial expiry date, unlocked modules, and sends a welcome email with your sign-in link."
        ),
    },
    {
        "id": "ob03",
        "slug": "onboarding_login_workspace",
        "caption_title": "Account Login & Subscription Access",
        "caption_text": "Sign in with registered credentials, access trial modules & preview upgrade entitlements",
        "narration": (
            "Next, click Go to Login Page and sign in using your registered business email and password. "
            "Once authenticated, you land directly inside your company workspace dashboard with live headcount capacity and activity logs. "
            "Opening the navigation menu reveals every module selected during registration ready for immediate use, while remaining enterprise modules display cleanly as locked upgrade previews. "
            "Finally, visiting Subscription Details shows your active plan, billable headcount limits, and grouped module entitlements. "
            f"Thank you for choosing {BRAND_SPOKEN} H R from R two Tech Solutions."
        ),
    },
]


async def synth_all():
    for sec in SECTIONS:
        mp3 = AUDIO_DIR / f"scene_{sec['id']}_{sec['slug']}.mp3"
        comm = edge_tts.Communicate(sec["narration"], TTS_VOICE, rate=TTS_RATE)
        await comm.save(str(mp3))


def get_superadmin_tokens() -> dict:
    sa = User.objects.filter(is_super_admin=True, is_active=True).order_by("id").first()
    if not sa:
        raise RuntimeError("No active Super Admin user found to showcase Subscription Plans.")
    refresh = RefreshToken.for_user(sa)
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "email": sa.email,
    }


def record_section(playwright, sec: dict, target_dur: float, action_fn, ffmpeg_exe: str):
    shot_path = SHOT_DIR / f"scene_{sec['id']}_{sec['slug']}.png"
    rec_path = REC_DIR / f"raw_{sec['id']}_{sec['slug']}.webm"
    tmp_dir = REC_DIR / f"_tmp_{sec['id']}"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True)

    browser = playwright.chromium.launch(channel="msedge", headless=True)
    ctx = browser.new_context(
        viewport={"width": 1920, "height": 1080},
        record_video_dir=str(tmp_dir),
        record_video_size={"width": 1920, "height": 1080},
    )
    ctx.add_init_script(OVERLAY_INIT_JS)
    page = ctx.new_page()
    t0 = time.monotonic()

    action_fn(page, ctx)
    page.screenshot(path=str(shot_path), full_page=False)

    elapsed = time.monotonic() - t0
    if elapsed < target_dur:
        page.wait_for_timeout(int((target_dur - elapsed) * 1000))

    raw_webm = Path(page.video.path())
    ctx.close()
    browser.close()

    shutil.copy2(raw_webm, rec_path)
    shutil.rmtree(tmp_dir, ignore_errors=True)

    raw_dur = get_duration(ffmpeg_exe, rec_path)
    actual_dur = max(target_dur, raw_dur + 0.35)
    extra_pad = max(0.0, actual_dur - raw_dur)
    vf = "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30"
    if extra_pad > 0.05:
        vf += f",tpad=stop_mode=clone:stop_duration={extra_pad:.3f}"

    norm_mp4 = REC_DIR / f"norm_{sec['id']}.mp4"
    subprocess.run(
        [
            ffmpeg_exe, "-y", "-i", str(rec_path),
            "-vf", vf,
            "-t", f"{actual_dur:.3f}",
            "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
            str(norm_mp4),
        ],
        capture_output=True,
        check=True,
    )
    return norm_mp4, actual_dur


def main():
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    for d in (AUDIO_DIR, ASSETS_DIR, REC_DIR, SHOT_DIR, FINAL_DIR, PUBLIC_VIDEO_DIR):
        d.mkdir(parents=True, exist_ok=True)

    print("[TTS] Synthesizing en-GB-SoniaNeural audio for Registration, Plans & Login...")
    asyncio.run(synth_all())

    # Build opening HTML card if needed
    svg_bytes = (ASSETS_DIR / "r2s-wordmark.svg").read_bytes()
    import base64
    logo_uri = "data:image/svg+xml;base64," + base64.b64encode(svg_bytes).decode("ascii")
    open_html = ASSETS_DIR / "opening_card.html"
    write_brand_card_html(open_html, "opening", logo_uri)

    sa_tokens = get_superadmin_tokens()
    suffix = uuid.uuid4().hex[:6]
    reg_company = f"Meridian Precision Pvt Ltd ({suffix})"
    reg_email = f"arjun.kapoor.{suffix}@meridiandemo.example"
    reg_pwd = "Meridian@2026!"

    # Clean up any prior Meridian demo records
    for old_t in Tenant.objects.filter(company_name__startswith="Meridian Precision Pvt Ltd"):
        cleanup_demo_tenant(old_t.id, [])
    User.objects.filter(email__endswith="@meridiandemo.example").delete()

    norm_segments = []
    audio_offsets = []
    cursor_time = 0.0

    try:
        with sync_playwright() as p:
            def act_plans(pg, ctx):
                pg.goto(open_html.as_uri(), wait_until="load")
                pg.wait_for_timeout(4200)
                pg.goto(f"{FRONTEND_URL}/login", wait_until="networkidle")
                pg.evaluate(
                    "([acc, ref]) => { localStorage.setItem('r2s_access_token', acc); localStorage.setItem('r2s_refresh_token', ref); }",
                    [sa_tokens["access"], sa_tokens["refresh"]],
                )
                pg.goto(f"{FRONTEND_URL}/saas/plans", wait_until="networkidle")
                pg.wait_for_timeout(1200)
                set_caption(pg, SECTIONS[0]["caption_title"], SECTIONS[0]["caption_text"], True)
                pg.locator(".r2s-card").first.wait_for(state="visible", timeout=10000)
                pg.wait_for_timeout(5500)
                pg.evaluate("localStorage.clear()")

            def act_register(pg, ctx):
                pg.goto(f"{FRONTEND_URL}/register", wait_until="networkidle")
                set_caption(pg, SECTIONS[1]["caption_title"], SECTIONS[1]["caption_text"], True)
                pg.wait_for_timeout(1200)

                f = pg.locator("form").first
                slow_type(f.locator('input[placeholder*="Acme Technologies"]'), reg_company, delay=22)
                slow_type(f.locator('input[placeholder="Your first name"]'), "Arjun", delay=24)
                slow_type(f.locator('input[placeholder="Your last name"]'), "Kapoor", delay=24)
                slow_type(f.locator('input[placeholder="name@company.com"]'), reg_email, delay=20)
                slow_type(f.locator('input[type="tel"]'), "9820144510", delay=22)
                slow_type(f.locator('input[placeholder="150"]'), "150", delay=25)
                slow_type(f.locator('input[placeholder="Min 8 characters"]'), reg_pwd, delay=20)
                slow_type(f.locator('input[placeholder="Re-enter password"]'), reg_pwd, delay=20)

                # Demonstrate module selection presets & individual toggle
                pg.get_by_role("button", name="HR + Payroll (5)").click()
                pg.wait_for_timeout(700)
                rec_chip = pg.locator("button.r2s-chip-interactive", has_text="Recruitment").first
                if rec_chip.count() > 0:
                    rec_chip.click()
                    pg.wait_for_timeout(600)

                pg.get_by_role("button", name="Start 14-Day Free Trial").click()
                pg.get_by_text("Trial Workspace Ready!").wait_for(state="visible", timeout=15000)
                pg.wait_for_timeout(2800)

            def act_login(pg, ctx):
                pg.goto(f"{FRONTEND_URL}/login", wait_until="networkidle")
                set_caption(pg, SECTIONS[2]["caption_title"], SECTIONS[2]["caption_text"], True)
                pg.wait_for_timeout(800)
                slow_type(pg.locator('input[type="email"]'), reg_email, delay=22)
                slow_type(pg.locator('input[type="password"]'), reg_pwd, delay=24)
                pg.click('button[type="submit"]')
                pg.wait_for_url("**/company/dashboard", timeout=15000)
                pg.wait_for_timeout(1800)

                # Show unlocked vs locked modules in sidebar
                pg.locator("aside.r2s-sidebar").hover()
                pg.wait_for_timeout(2500)

                # Inspect Subscription Details page
                nav_sidebar(pg, "/company/subscription")
                pg.wait_for_timeout(3200)

            actions = {"ob01": act_plans, "ob02": act_register, "ob03": act_login}

            for sec in SECTIONS:
                mp3 = AUDIO_DIR / f"scene_{sec['id']}_{sec['slug']}.mp3"
                audio_dur = get_duration(ffmpeg_exe, mp3)
                target_dur = max(audio_dur + 1.6, 10.0)
                print(f"[CAPTURE] {sec['caption_title']} (target {target_dur:.1f}s)...")
                norm_mp4, actual_dur = record_section(p, sec, target_dur, actions[sec["id"]], ffmpeg_exe)
                norm_segments.append(norm_mp4)
                audio_offsets.append({"audio": str(mp3), "start_sec": cursor_time + 0.70})
                cursor_time += actual_dur

        concat_txt = REC_DIR / "concat_onboarding.txt"
        concat_txt.write_text("\n".join(f"file '{seg.as_posix()}'" for seg in norm_segments), encoding="utf-8")
        silent_mp4 = REC_DIR / "combined_onboarding_silent.mp4"
        subprocess.run(
            [ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(silent_mp4)],
            capture_output=True,
            check=True,
        )

        total_dur = get_duration(ffmpeg_exe, silent_mp4)
        bgm_path = ASSETS_DIR / "corporate_bgm.mp3"
        final_mp4 = FINAL_DIR / f"{BRAND_NAME.lower()}_company_registration_plans_login_demo.mp4"
        public_mp4 = PUBLIC_VIDEO_DIR / "company-onboarding-login.mp4"

        cmd = [ffmpeg_exe, "-y", "-i", str(silent_mp4), "-i", str(bgm_path)]
        filter_parts = [f"[1:a]atrim=0:{total_dur:.2f},volume=0.07[bgm]"]
        voice_labels = []
        for idx, ao in enumerate(audio_offsets):
            cmd.extend(["-i", ao["audio"]])
            delay_ms = int(ao["start_sec"] * 1000)
            lbl = f"v{idx}"
            filter_parts.append(f"[{idx + 2}:a]adelay={delay_ms}|{delay_ms},volume=1.35[{lbl}]")
            voice_labels.append(f"[{lbl}]")
        filter_parts.append(f"{''.join(voice_labels)}amix=inputs={len(audio_offsets)}:normalize=0[narration]")
        filter_parts.append(f"[narration][bgm]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[aout]")

        cmd.extend(
            [
                "-filter_complex", ";".join(filter_parts),
                "-map", "0:v", "-map", "[aout]",
                "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
                "-movflags", "+faststart",
                str(final_mp4),
            ]
        )
        print(f"[RENDER] Rendering -> {final_mp4} ({total_dur:.1f}s)...")
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"FFmpeg mux failed:\n{res.stderr}")

        shutil.copy2(final_mp4, public_mp4)
        for seg in norm_segments:
            seg.unlink(missing_ok=True)
        concat_txt.unlink(missing_ok=True)
        silent_mp4.unlink(missing_ok=True)

        # Update manifest.json with ONBOARDING_TOUR entry
        mf_path = PUBLIC_VIDEO_DIR / "manifest.json"
        if mf_path.exists():
            mf_data = json.loads(mf_path.read_text(encoding="utf-8"))
        else:
            mf_data = {"videos": []}
        videos = [v for v in mf_data.get("videos", []) if v.get("module_code") != "ONBOARDING_TOUR"]
        videos.insert(
            0,
            {
                "module_code": "ONBOARDING_TOUR",
                "title": "Company Registration, Plans & Account Login",
                "subtitle": "Starter/Growth/Enterprise Plans, 14-Day Trial Registration & Workspace Login",
                "status": "ready",
                "video_url": "/demo-videos/company-onboarding-login.mp4",
                "duration_seconds": round(get_duration(ffmpeg_exe, public_mp4), 1),
                "updated_at": datetime.now(dt_timezone.utc).isoformat(),
            },
        )
        mf_data["videos"] = videos
        mf_path.write_text(json.dumps(mf_data, indent=2), encoding="utf-8")

        print(f"[SUCCESS] Saved Full HD Onboarding Video -> {final_mp4} ({total_dur:.1f}s)")
        print(f"[PUBLISHED] {public_mp4} & updated {mf_path}")
    finally:
        for t in Tenant.objects.filter(company_name__startswith="Meridian Precision Pvt Ltd"):
            cleanup_demo_tenant(t.id, [reg_email])
        User.objects.filter(email=reg_email).delete()
        print("[CLEAN] Removed ephemeral Meridian Precision demo tenant & user")


if __name__ == "__main__":
    main()
