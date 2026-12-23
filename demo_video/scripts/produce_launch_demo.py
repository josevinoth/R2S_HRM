"""
Complete R2S HR Walkthrough (Full Launch Video) Producer — MedAxis Edition

Produces the 19-part (~20-21 min), slow-paced, audio/video synchronized Full HD
(1920x1080 @ 30 FPS) product launch video using the persistent MedAxis demo
company (`MedAxis Healthcare Solutions Pvt. Ltd.`).

Features:
  - Uses persistent MedAxis tenant refreshed cleanly to pre-demo state before recording
  - Leaves MedAxis persisted at 20 employees (EMP-0001..EMP-0019 + EMP-0020 Rohan S)
  - Dedicated 4.0s branded title cards before major modules (Parts 3..18)
  - Slow, calm screen interactions (long dashboard/chart/form/confirmation holds)
  - Strict per-scene audio/video muxing (zero cumulative drift, never clips narration)
  - Looped soft corporate background music across full 20+ minute runtime
  - Updates ONLY `r2s_hr_product_demo.mp4`, `full-product-tour.mp4`, and `FULL_TOUR` in manifest.json

Usage:
    backend\\.venv\\Scripts\\python.exe demo_video\\scripts\\produce_launch_demo.py
    backend\\.venv\\Scripts\\python.exe demo_video\\scripts\\produce_launch_demo.py --scenes 12a,12b
"""

import base64
from datetime import date, timedelta
import html
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

SCRIPT_DIR = Path(__file__).resolve().parent
DEMO_ROOT = SCRIPT_DIR.parent
REPO_ROOT = DEMO_ROOT.parent
BACKEND_DIR = REPO_ROOT / "backend"

LAUNCH_AUDIO_DIR = DEMO_ROOT / "audio" / "launch"
ASSETS_DIR = DEMO_ROOT / "assets"
LAUNCH_REC_DIR = DEMO_ROOT / "recordings" / "launch"
LAUNCH_SHOT_DIR = DEMO_ROOT / "screenshots" / "launch"
FINAL_DIR = DEMO_ROOT / "final"
PUBLIC_VIDEO_DIR = REPO_ROOT / "frontend" / "public" / "demo-videos"

FRONTEND_URL = os.environ.get("R2S_DEMO_FRONTEND_URL", "http://localhost:5173")

sys.path.insert(0, str(SCRIPT_DIR))
from launch_narration_scripts import BRAND_NAME, get_launch_scenes

sys.path.insert(0, str(BACKEND_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
import django

django.setup()

from django.core.management import call_command
from apps.employees.models import Employee
from apps.tenants.models import Tenant


OVERLAY_INIT_JS = """
(() => {
  const ensureOverlay = () => {
    if (!document.body) return;
    if (!document.getElementById('r2s-demo-style')) {
      const style = document.createElement('style');
      style.id = 'r2s-demo-style';
      style.textContent = `
        #r2s-lower-third {
          position: fixed;
          left: 28px;
          bottom: 22px;
          z-index: 999999;
          background: rgba(15, 23, 42, 0.90);
          border-left: 5px solid #3DD2CC;
          color: #f8fafc;
          padding: 12px 20px;
          border-radius: 10px;
          box-shadow: 0 12px 30px rgba(0, 0, 0, 0.35);
          font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
          max-width: 720px;
          backdrop-filter: blur(8px);
          transition: opacity 0.35s ease, transform 0.35s ease;
          pointer-events: none;
        }
        #r2s-lower-third.hidden {
          opacity: 0;
          transform: translateY(12px);
        }
        #r2s-lt-title {
          font-size: 16px;
          font-weight: 700;
          letter-spacing: 0.01em;
          color: #3DD2CC;
          margin-bottom: 3px;
        }
        #r2s-lt-sub {
          font-size: 13px;
          color: #e2e8f0;
          line-height: 1.35;
        }
        .r2s-demo-highlight {
          outline: 3px solid #3DD2CC !important;
          outline-offset: 4px !important;
          box-shadow: 0 0 0 6px rgba(61, 210, 204, 0.25) !important;
          transition: outline 0.25s ease, box-shadow 0.25s ease !important;
        }
      `;
      document.head.appendChild(style);
    }
    if (!document.getElementById('r2s-lower-third')) {
      const box = document.createElement('div');
      box.id = 'r2s-lower-third';
      box.className = 'hidden';
      box.innerHTML = '<div id="r2s-lt-title"></div><div id="r2s-lt-sub"></div>';
      document.body.appendChild(box);
    }
  };
  window.__r2sSetLowerThird = (title, sub, show) => {
    ensureOverlay();
    const box = document.getElementById('r2s-lower-third');
    if (!box) return;
    document.getElementById('r2s-lt-title').textContent = title || '';
    document.getElementById('r2s-lt-sub').textContent = sub || '';
    if (show) box.classList.remove('hidden');
    else box.classList.add('hidden');
  };
  window.__r2sHighlightSelector = (sel) => {
    try {
      document.querySelectorAll('.r2s-demo-highlight').forEach(el => el.classList.remove('r2s-demo-highlight'));
      const el = document.querySelector(sel);
      if (el) {
        el.scrollIntoView({ behavior: 'smooth', block: 'center' });
        el.classList.add('r2s-demo-highlight');
      }
    } catch {}
  };
  document.addEventListener('DOMContentLoaded', ensureOverlay);
  setInterval(ensureOverlay, 250);
})();
"""


def get_duration(ffmpeg_exe: str, path: Path) -> float:
    proc = subprocess.run([ffmpeg_exe, "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr)
    if not m:
        return 10.0
    h, mn, sc = m.groups()
    return int(h) * 3600 + int(mn) * 60 + float(sc)


def next_weekday(start_d: date, days_ahead: int = 2) -> date:
    d = start_d + timedelta(days=days_ahead)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def set_caption(page, title: str, subtitle: str, show: bool = True):
    page.evaluate(
        "([t, s, sh]) => window.__r2sSetLowerThird && window.__r2sSetLowerThird(t, s, sh)",
        [title, subtitle, show],
    )


def highlight(page, selector: str):
    page.evaluate(
        "(sel) => window.__r2sHighlightSelector && window.__r2sHighlightSelector(sel)",
        selector,
    )


def nav_sidebar(page, href: str):
    page.locator("aside.r2s-sidebar").hover()
    page.wait_for_timeout(450)
    link = page.locator(f'a[href="{href}"]').first
    if link.count() > 0:
        link.scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        link.click()
        page.wait_for_url(f"**{href}*", timeout=15000)
    else:
        page.goto(f"{FRONTEND_URL}{href}", wait_until="networkidle")
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(900)


def slow_type(locator, text: str, delay: int = 44):
    locator.scroll_into_view_if_needed()
    locator.click()
    locator.fill("")
    locator.type(text, delay=delay)


def ui_login(page, email: str, pwd: str):
    page.goto(f"{FRONTEND_URL}/login", wait_until="networkidle")
    page.evaluate("localStorage.clear()")
    page.goto(f"{FRONTEND_URL}/login", wait_until="networkidle")
    page.wait_for_timeout(700)
    slow_type(page.locator('input[type="email"]'), email, delay=38)
    page.wait_for_timeout(400)
    page.fill('input[type="password"]', pwd)
    page.wait_for_timeout(500)
    page.click('button[type="submit"]')
    page.wait_for_url("**/company/dashboard", timeout=20000)
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1200)


def render_html_card_to_png(playwright, html_str: str, out_png: Path):
    tmp_html = out_png.with_suffix(".html")
    tmp_html.write_text(html_str, encoding="utf-8")
    b = playwright.chromium.launch(channel="msedge", headless=True)
    ctx = b.new_context(viewport={"width": 1920, "height": 1080})
    pg = ctx.new_page()
    pg.goto(tmp_html.as_uri(), wait_until="load")
    pg.wait_for_timeout(200)
    pg.screenshot(path=str(out_png), full_page=False)
    ctx.close()
    b.close()
    tmp_html.unlink(missing_ok=True)


def build_brand_card_html(title: str, subtitle: str, eyebrow: str, logo_uri: str, footer: str = "A Product by R2 Tech Solutions") -> str:
    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1920px; height: 1080px;
    background: radial-gradient(circle at 20% 25%, #163a57 0%, #0b1b2b 58%, #07111d 100%);
    color: #f8fafc;
    font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    display: flex; align-items: center; justify-content: center;
    position: relative; overflow: hidden;
  }}
  .glow {{
    position: absolute; width: 920px; height: 920px; border-radius: 50%;
    background: radial-gradient(circle, rgba(61, 210, 204, 0.16), transparent 68%);
    top: -180px; right: -160px;
  }}
  .card {{
    position: relative; z-index: 2; max-width: 1380px; text-align: center; padding: 56px 76px;
    border: 1px solid rgba(61, 210, 204, 0.28);
    border-radius: 26px;
    background: rgba(15, 34, 54, 0.65);
    box-shadow: 0 32px 80px rgba(0,0,0,0.45);
  }}
  .logo-wrap {{
    display: inline-flex; align-items: center; justify-content: center;
    background: #ffffff; border-radius: 16px; padding: 14px 28px;
    margin-bottom: 30px; box-shadow: 0 12px 28px rgba(0,0,0,0.28);
  }}
  .logo-wrap img {{ height: 64px; display: block; }}
  .eyebrow {{
    color: #3DD2CC; font-size: 20px; font-weight: 700;
    letter-spacing: 0.12em; text-transform: uppercase; margin-bottom: 16px;
  }}
  h1 {{ font-size: 56px; font-weight: 800; line-height: 1.15; margin-bottom: 20px; color: #ffffff; }}
  p.sub {{ font-size: 28px; color: #cbd5e1; line-height: 1.45; margin-bottom: 28px; }}
  .footer {{
    display: inline-block; padding: 10px 24px; border-radius: 999px;
    background: rgba(61, 210, 204, 0.14); border: 1px solid rgba(61, 210, 204, 0.35);
    color: #3DD2CC; font-size: 18px; font-weight: 600;
  }}
</style>
</head>
<body>
  <div class="glow"></div>
  <div class="card">
    <div class="logo-wrap"><img src="{logo_uri}" alt="R2S HR" /></div>
    <div class="eyebrow">{html.escape(eyebrow)}</div>
    <h1>{html.escape(title)}</h1>
    <p class="sub">{html.escape(subtitle)}</p>
    <div class="footer">{html.escape(footer)}</div>
  </div>
</body>
</html>"""


def make_title_clip(playwright, ffmpeg_exe: str, title: str, sub: str, eyebrow: str, logo_uri: str, out_mp4: Path, dur: float = 4.0):
    png_path = out_mp4.with_suffix(".png")
    render_html_card_to_png(playwright, build_brand_card_html(title, sub, eyebrow, logo_uri), png_path)
    fade_out = max(0.2, dur - 0.35)
    subprocess.run(
        [
            ffmpeg_exe, "-y",
            "-loop", "1", "-t", f"{dur:.3f}", "-i", str(png_path),
            "-vf", f"scale=1920:1080,fps=30,format=yuv420p,fade=t=in:st=0:d=0.35,fade=t=out:st={fade_out:.3f}:d=0.35",
            "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
            str(out_mp4),
        ],
        capture_output=True,
        check=True,
    )
    png_path.unlink(missing_ok=True)


def capture_live_screen(playwright, scene: dict, target_live_dur: float, action_fn, shot_path: Path, raw_webm_dst: Path, out_live_mp4: Path, ffmpeg_exe: str, storage_state=None):
    tmp_dir = LAUNCH_REC_DIR / f"_tmp_{scene['id']}"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True)

    browser = playwright.chromium.launch(channel="msedge", headless=True)
    ctx_kwargs = {
        "viewport": {"width": 1920, "height": 1080},
        "record_video_dir": str(tmp_dir),
        "record_video_size": {"width": 1920, "height": 1080},
    }
    if storage_state:
        ctx_kwargs["storage_state"] = storage_state
    context = browser.new_context(**ctx_kwargs)
    context.add_init_script(OVERLAY_INIT_JS)
    page = context.new_page()

    t0 = time.monotonic()
    action_fn(page, context)
    page.screenshot(path=str(shot_path), full_page=False)

    elapsed = time.monotonic() - t0
    if elapsed < target_live_dur:
        page.wait_for_timeout(int((target_live_dur - elapsed) * 1000))

    raw_webm = Path(page.video.path())
    context.close()
    browser.close()

    shutil.copy2(raw_webm, raw_webm_dst)
    shutil.rmtree(tmp_dir, ignore_errors=True)

    raw_dur = get_duration(ffmpeg_exe, raw_webm_dst)
    actual_live_dur = max(target_live_dur, raw_dur + 0.5)
    extra_pad = max(0.0, actual_live_dur - raw_dur)
    vf = "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p"
    if extra_pad > 0.05:
        vf += f",tpad=stop_mode=clone:stop_duration={extra_pad:.3f}"
    subprocess.run(
        [
            ffmpeg_exe, "-y", "-i", str(raw_webm_dst),
            "-vf", vf,
            "-t", f"{actual_live_dur:.3f}",
            "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
            str(out_live_mp4),
        ],
        capture_output=True,
        check=True,
    )
    return actual_live_dur


def mux_synced_scene(
    ffmpeg_exe: str,
    title_mp4: Path | None,
    live_mp4: Path,
    audio_mp3: Path,
    bgm_mp3: Path,
    nar_delay_ms: int,
    total_scene_dur: float,
    out_clip_mp4: Path,
):
    """Combine optional title card + live video, then mix delayed narration + looped BGM."""
    video_in = live_mp4
    joined_tmp = None
    if title_mp4 and title_mp4.exists():
        joined_tmp = out_clip_mp4.with_name(out_clip_mp4.stem + "_vonly.mp4")
        list_txt = out_clip_mp4.with_suffix(".txt")
        list_txt.write_text(
            f"file '{title_mp4.as_posix()}'\nfile '{live_mp4.as_posix()}'\n",
            encoding="utf-8",
        )
        subprocess.run(
            [ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(list_txt), "-c", "copy", str(joined_tmp)],
            capture_output=True,
            check=True,
        )
        list_txt.unlink(missing_ok=True)
        video_in = joined_tmp

    cmd = [
        ffmpeg_exe, "-y",
        "-i", str(video_in),
        "-i", str(audio_mp3),
        "-stream_loop", "-1", "-i", str(bgm_mp3),
        "-filter_complex",
        (
            f"[1:a]adelay={nar_delay_ms}|{nar_delay_ms},volume=1.38[nar];"
            f"[2:a]atrim=0:{total_scene_dur:.3f},volume=0.065[bgm];"
            f"[nar][bgm]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[aout]"
        ),
        "-t", f"{total_scene_dur:.3f}",
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
        "-movflags", "+faststart",
        str(out_clip_mp4),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if joined_tmp:
        joined_tmp.unlink(missing_ok=True)
    if res.returncode != 0:
        raise RuntimeError(f"Mux failed for {out_clip_mp4.name}:\n{res.stderr}")


def main():
    selected_arg = None
    for i, arg in enumerate(sys.argv[1:]):
        if arg == "--scenes" and i + 2 < len(sys.argv):
            selected_arg = {x.strip().lower() for x in sys.argv[i + 2].split(",") if x.strip()}
        elif arg.startswith("--scenes="):
            selected_arg = {x.strip().lower() for x in arg.split("=", 1)[1].split(",") if x.strip()}

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    for d in (ASSETS_DIR, LAUNCH_REC_DIR, LAUNCH_SHOT_DIR, FINAL_DIR):
        d.mkdir(parents=True, exist_ok=True)

    # Local dev runtime password (never written to disk/code)
    runtime_pwd = os.environ.get("MEDAXIS_DEMO_PASSWORD") or f"MedAxis!{secrets.token_urlsafe(10)}"

    # Ensure MedAxis persistent data starts cleanly from 19-employee pre-demo baseline when running full shoot
    if not selected_arg:
        if Tenant.objects.filter(company_name="MedAxis Healthcare Solutions Pvt. Ltd.").exists():
            call_command("refresh_medaxis_demo", pre_demo=True, confirm=True, password=runtime_pwd)
        else:
            call_command("seed_medaxis_demo", password=runtime_pwd)
    else:
        call_command("seed_medaxis_demo", password=runtime_pwd)

    audio_meta = json.loads((LAUNCH_AUDIO_DIR / "launch_audio_manifest.json").read_text(encoding="utf-8"))
    audio_by_id = {s["id"]: s for s in audio_meta["scenes"]}
    scenes = get_launch_scenes()
    scene_by_id = {s["id"]: s for s in scenes}

    svg_bytes = (ASSETS_DIR / "r2s-wordmark.svg").read_bytes()
    logo_uri = "data:image/svg+xml;base64," + base64.b64encode(svg_bytes).decode("ascii")
    bgm_mp3 = ASSETS_DIR / "corporate_bgm.mp3"

    CEO_EMAIL = "arjun.mehta@medaxisdemo.example"
    HR_EMAIL = "ananya.sharma@medaxisdemo.example"
    MEERA_EMAIL = "meera.iyer@medaxisdemo.example"
    AJAY_EMAIL = "ajay.kumar@medaxisdemo.example"

    clip_paths = []
    timing_rows = []
    cursor_time = 0.0

    with sync_playwright() as p:
        # Prepare isolated authenticated storage states silently for instant scene transitions
        def make_state(email: str):
            b = p.chromium.launch(channel="msedge", headless=True)
            c = b.new_context(viewport={"width": 1920, "height": 1080})
            pg = c.new_page()
            ui_login(pg, email, runtime_pwd)
            st = c.storage_state()
            c.close()
            b.close()
            return st

        print("[AUTH] Preparing MedAxis session states (CEO, HR Admin, Reporting Manager, Employee)...")
        ceo_state = make_state(CEO_EMAIL)
        hr_state = make_state(HR_EMAIL)
        meera_state = make_state(MEERA_EMAIL)
        ajay_state = make_state(AJAY_EMAIL)

        leave_target_date = next_weekday(date.today(), 3).isoformat()

        # Scene Action Definitions (slow-paced, matched to narration)
        def act_01(pg, ctx):
            card_png = LAUNCH_SHOT_DIR / "_tmp_card01.png"
            render_html_card_to_png(
                p,
                build_brand_card_html(
                    f"{BRAND_NAME} HR — Human Resource Management Platform",
                    "A Smarter Way to Manage Your Workforce · Complete Product Walkthrough",
                    "Enterprise SaaS Launch Showcase",
                    logo_uri,
                ),
                card_png,
            )
            pg.goto(card_png.as_uri(), wait_until="load")
            pg.wait_for_timeout(4500)
            card_png.unlink(missing_ok=True)

        def act_02(pg, ctx):
            card_png = LAUNCH_SHOT_DIR / "_tmp_card02.png"
            render_html_card_to_png(
                p,
                build_brand_card_html(
                    "MedAxis Healthcare Solutions Pvt. Ltd.",
                    "US Healthcare RCM & Medical Coding Delivery Centre · Chennai, Tamil Nadu · 19 Initial Specialists",
                    "Customer Case Study",
                    logo_uri,
                    footer="Chennai Delivery Centre Launch Story",
                ),
                card_png,
            )
            pg.goto(card_png.as_uri(), wait_until="load")
            pg.wait_for_timeout(14000)
            pg.goto(f"{FRONTEND_URL}/login", wait_until="networkidle")
            set_caption(pg, scene_by_id["02"]["caption_title"], scene_by_id["02"]["caption_text"], True)
            pg.wait_for_timeout(3500)
            highlight(pg, 'input[type="email"]')
            pg.wait_for_timeout(2000)
            card_png.unlink(missing_ok=True)

        def act_03(pg, ctx):
            pg.goto(f"{FRONTEND_URL}/company/profile", wait_until="networkidle")
            set_caption(pg, scene_by_id["03"]["caption_title"], scene_by_id["03"]["caption_text"], True)
            pg.wait_for_timeout(4500)
            highlight(pg, 'img[alt="Company Logo"]')
            pg.wait_for_timeout(3200)
            pg.evaluate("window.scrollBy({top: 260, behavior: 'smooth'})")
            pg.wait_for_timeout(4000)
            pg.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
            pg.wait_for_timeout(1200)
            nav_sidebar(pg, "/company/subscription")
            pg.wait_for_timeout(4500)

        def act_04(pg, ctx):
            pg.goto(f"{FRONTEND_URL}/company/organization", wait_until="networkidle")
            set_caption(pg, scene_by_id["04"]["caption_title"], scene_by_id["04"]["caption_text"], True)
            pg.wait_for_timeout(4800)
            pg.evaluate("window.scrollBy({top: 320, behavior: 'smooth'})")
            pg.wait_for_timeout(4500)
            pg.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
            pg.wait_for_timeout(1000)
            nav_sidebar(pg, "/company/org-chart")
            pg.wait_for_timeout(5500)
            pg.evaluate("window.scrollBy({top: 320, behavior: 'smooth'})")
            pg.wait_for_timeout(4500)
            pg.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
            pg.wait_for_timeout(1500)

        def act_05(pg, ctx):
            pg.goto(f"{FRONTEND_URL}/company/recruitment/jobs", wait_until="networkidle")
            set_caption(pg, scene_by_id["05"]["caption_title"], scene_by_id["05"]["caption_text"], True)
            pg.wait_for_timeout(4200)
            highlight(pg, "table")
            pg.wait_for_timeout(3500)
            nav_sidebar(pg, "/company/recruitment/tracking")
            pg.wait_for_timeout(3500)
            highlight(pg, "form")
            pg.wait_for_timeout(4000)

        def act_06(pg, ctx):
            pg.goto(f"{FRONTEND_URL}/company/recruitment/tracking", wait_until="networkidle")
            set_caption(pg, scene_by_id["06"]["caption_title"], scene_by_id["06"]["caption_text"], True)
            pg.wait_for_timeout(3500)
            pg.evaluate("window.scrollBy({top: 360, behavior: 'smooth'})")
            pg.wait_for_timeout(4500)
            tl_btn = pg.locator('button[title="View Stage Timestamps & Audit Timeline"]').first
            if tl_btn.count() > 0:
                tl_btn.click()
                pg.wait_for_timeout(5500)
                pg.evaluate("window.scrollBy({top: 180, behavior: 'smooth'})")
                pg.wait_for_timeout(4000)
                close_tl = pg.get_by_role("button", name="Close").first
                if close_tl.count() > 0:
                    close_tl.click()
                    pg.wait_for_timeout(1000)

        def act_07(pg, ctx):
            pg.goto(f"{FRONTEND_URL}/company/recruitment/tracking", wait_until="networkidle")
            set_caption(pg, scene_by_id["07"]["caption_title"], scene_by_id["07"]["caption_text"], True)
            pg.wait_for_timeout(2800)
            pg.evaluate("window.scrollBy({top: 320, behavior: 'smooth'})")
            pg.wait_for_timeout(2400)
            kav_row = pg.locator("tr", has_text="Kavitha R").first
            if kav_row.count() > 0:
                iv_btn = kav_row.locator('button[title="Schedule Interview"]').first
                if iv_btn.count() > 0:
                    iv_btn.click()
                    pg.wait_for_timeout(3500)
                    pg.evaluate("window.scrollTo({top: 260, behavior: 'smooth'})")
                    pg.wait_for_timeout(4000)
                    cancel_btn = pg.get_by_role("button", name="Cancel").first
                    if cancel_btn.count() > 0:
                        cancel_btn.click()
                        pg.wait_for_timeout(1500)

        def act_08(pg, ctx):
            pg.goto(f"{FRONTEND_URL}/company/recruitment/tracking", wait_until="networkidle")
            set_caption(pg, scene_by_id["08"]["caption_title"], scene_by_id["08"]["caption_text"], True)
            pg.wait_for_timeout(2500)
            rb_btn = pg.get_by_role("button", name="Role Salary Bands").first
            if rb_btn.count() > 0:
                rb_btn.click()
                pg.wait_for_timeout(4800)
                rb_btn.click()
                pg.wait_for_timeout(1200)
            pg.evaluate("window.scrollBy({top: 320, behavior: 'smooth'})")
            pg.wait_for_timeout(2500)
            aish_row = pg.locator("tr", has_text="Aishwarya M").first
            if aish_row.count() > 0:
                off_btn = aish_row.locator("button", has_text="Offer").first
                if off_btn.count() > 0:
                    off_btn.click()
                    pg.wait_for_timeout(5500)
                    pg.evaluate("window.scrollBy({top: 220, behavior: 'smooth'})")
                    pg.wait_for_timeout(4500)
                    c_btn = pg.get_by_role("button", name="Close").first
                    if c_btn.count() > 0:
                        c_btn.click()
                        pg.wait_for_timeout(1200)

        def act_09(pg, ctx):
            pg.goto(f"{FRONTEND_URL}/company/recruitment/tracking", wait_until="networkidle")
            set_caption(pg, scene_by_id["09"]["caption_title"], scene_by_id["09"]["caption_text"], True)
            pg.wait_for_timeout(3200)
            pg.evaluate("window.scrollBy({top: 340, behavior: 'smooth'})")
            pg.wait_for_timeout(3000)
            rohan_row = pg.locator("tr", has_text="Rohan S").first
            if rohan_row.count() > 0:
                hire_btn = rohan_row.get_by_role("button", name="Process Hire").first
                if hire_btn.count() > 0:
                    highlight(pg, 'button:has-text("Process Hire")')
                    pg.wait_for_timeout(2000)
                    hire_btn.click()
                    pg.wait_for_timeout(4000)
            nav_sidebar(pg, "/company/employees")
            pg.wait_for_timeout(4500)
            pg.evaluate("window.scrollBy({top: 350, behavior: 'smooth'})")
            pg.wait_for_timeout(3500)

        def act_10(pg, ctx):
            pg.goto(f"{FRONTEND_URL}/company/employees", wait_until="networkidle")
            set_caption(pg, scene_by_id["10"]["caption_title"], scene_by_id["10"]["caption_text"], True)
            pg.wait_for_timeout(3500)
            search = pg.locator('input[placeholder*="Search"]').first
            if search.count() > 0:
                slow_type(search, "Ajay Kumar", delay=48)
                pg.wait_for_timeout(2800)
            ajay_link = pg.get_by_role("link", name="Ajay Kumar").first
            if ajay_link.count() > 0:
                ajay_link.click()
                pg.wait_for_url("**/company/employees/*", timeout=15000)
                pg.wait_for_load_state("networkidle")
                pg.wait_for_timeout(3200)
                for tab_lbl in ("Personal & Emergency", "Statutory & Bank", "Onboarding", "Documents & Lifecycle"):
                    tb = pg.locator("button.nav-link", has_text=tab_lbl).first
                    if tb.count() > 0:
                        tb.click()
                        pg.wait_for_timeout(2800)

        def act_11(pg, ctx):
            pg.goto(f"{FRONTEND_URL}/company/users", wait_until="networkidle")
            set_caption(pg, scene_by_id["11"]["caption_title"], scene_by_id["11"]["caption_text"], True)
            pg.wait_for_timeout(5000)
            pg.evaluate("window.scrollBy({top: 300, behavior: 'smooth'})")
            pg.wait_for_timeout(4000)
            pg.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
            pg.wait_for_timeout(1200)
            nav_sidebar(pg, "/company/roles")
            pg.wait_for_timeout(5500)
            pg.evaluate("window.scrollBy({top: 260, behavior: 'smooth'})")
            pg.wait_for_timeout(4500)

        # ---- PART 12: EXPANDED MY ESS WALKTHROUGH ----
        def act_12a(pg, ctx):
            ui_login(pg, AJAY_EMAIL, runtime_pwd)
            set_caption(pg, scene_by_id["12a"]["caption_title"], scene_by_id["12a"]["caption_text"], True)
            pg.wait_for_timeout(3500)
            pg.locator("aside.r2s-sidebar").hover()
            pg.wait_for_timeout(4200)
            pg.mouse.move(960, 420)
            pg.wait_for_timeout(2500)
            highlight(pg, ".r2s-stat-card")
            pg.wait_for_timeout(4000)
            pg.evaluate("window.scrollBy({top: 260, behavior: 'smooth'})")
            pg.wait_for_timeout(4500)
            pg.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
            pg.wait_for_timeout(2000)

        def act_12b(pg, ctx):
            pg.goto(f"{FRONTEND_URL}/company/my-profile", wait_until="networkidle")
            set_caption(pg, scene_by_id["12b"]["caption_title"], scene_by_id["12b"]["caption_text"], True)
            pg.wait_for_timeout(4800)
            addr = pg.locator("textarea").first
            if addr.count() > 0:
                slow_type(addr, "24B, Lake View Road, Velachery, Chennai 600042", delay=42)
                pg.wait_for_timeout(1200)
                upd_btn = pg.get_by_role("button", name="Update Contact Details").first
                if upd_btn.count() > 0:
                    upd_btn.click()
                    pg.wait_for_timeout(3000)
            pg.evaluate("window.scrollBy({top: 480, behavior: 'smooth'})")
            pg.wait_for_timeout(4500)
            nav_sidebar(pg, "/company/my-attendance")
            pg.wait_for_timeout(3500)
            punch_in = pg.get_by_role("button", name="Punch In").first
            if punch_in.count() > 0 and punch_in.is_enabled():
                punch_in.click()
                pg.wait_for_timeout(3500)
            pg.evaluate("window.scrollBy({top: 280, behavior: 'smooth'})")
            pg.wait_for_timeout(3500)

        def act_12c(pg, ctx):
            pg.goto(f"{FRONTEND_URL}/company/my-leaves", wait_until="networkidle")
            set_caption(pg, scene_by_id["12c"]["caption_title"], scene_by_id["12c"]["caption_text"], True)
            pg.wait_for_timeout(4000)
            highlight(pg, ".r2s-stat-card")
            pg.wait_for_timeout(3200)
            lf = pg.locator("form").first
            date_inps = lf.locator('input[type="date"]')
            if date_inps.count() >= 2:
                date_inps.nth(0).fill(leave_target_date)
                pg.wait_for_timeout(800)
                date_inps.nth(1).fill(leave_target_date)
                pg.wait_for_timeout(1000)
            rsn = lf.locator("textarea").first
            if rsn.count() > 0:
                slow_type(rsn, "Family appointment in Chennai", delay=48)
                pg.wait_for_timeout(1200)
            sub_btn = pg.get_by_role("button", name="Submit Leave Request").first
            if sub_btn.count() > 0:
                sub_btn.click()
                pg.wait_for_timeout(4200)
            pg.evaluate("window.scrollBy({top: 220, behavior: 'smooth'})")
            pg.wait_for_timeout(3500)

        def act_12d(pg, ctx):
            pg.goto(f"{FRONTEND_URL}/company/my-team", wait_until="networkidle")
            set_caption(pg, scene_by_id["12d"]["caption_title"], scene_by_id["12d"]["caption_text"], True)
            pg.wait_for_timeout(4800)
            app_btn = pg.get_by_role("button", name="Approve").first
            if app_btn.count() > 0:
                highlight(pg, 'button:has-text("Approve")')
                pg.wait_for_timeout(2000)
                app_btn.click()
                pg.wait_for_timeout(4200)
            # Switch back to Ajay to confirm updated CL balance and Approved status
            pg.evaluate("localStorage.clear()")
            ui_login(pg, AJAY_EMAIL, runtime_pwd)
            nav_sidebar(pg, "/company/my-leaves")
            pg.wait_for_timeout(5500)

        def act_12e(pg, ctx):
            pg.goto(f"{FRONTEND_URL}/company/my-payslips", wait_until="networkidle")
            set_caption(pg, scene_by_id["12e"]["caption_title"], scene_by_id["12e"]["caption_text"], True)
            pg.wait_for_timeout(5000)
            pr_btn = pg.get_by_role("button", name="Print").first
            if pr_btn.count() > 0:
                pr_btn.click()
                pg.wait_for_timeout(4500)
                cl_btn = pg.get_by_role("button", name="Close").first
                if cl_btn.count() > 0:
                    cl_btn.click()
                    pg.wait_for_timeout(1200)
            nav_sidebar(pg, "/company/my-requests")
            pg.wait_for_timeout(4000)
            exp_tab = pg.get_by_role("button", name="Expense Claims").first
            if exp_tab.count() > 0:
                exp_tab.click()
                pg.wait_for_timeout(3500)
            nav_sidebar(pg, "/company/noticeboard")
            pg.wait_for_timeout(4500)

        # ---- PART 13-19: ADMIN & BI WALKTHROUGH ----
        def act_13(pg, ctx):
            pg.goto(f"{FRONTEND_URL}/company/shifts", wait_until="networkidle")
            set_caption(pg, scene_by_id["13"]["caption_title"], scene_by_id["13"]["caption_text"], True)
            pg.wait_for_timeout(4500)
            nav_sidebar(pg, "/company/shift-roster")
            pg.wait_for_timeout(4500)
            nav_sidebar(pg, "/company/attendance")
            pg.wait_for_timeout(5000)

        def act_14(pg, ctx):
            pg.goto(f"{FRONTEND_URL}/company/leaves", wait_until="networkidle")
            set_caption(pg, scene_by_id["14"]["caption_title"], scene_by_id["14"]["caption_text"], True)
            pg.wait_for_timeout(5000)
            pg.evaluate("window.scrollBy({top: 280, behavior: 'smooth'})")
            pg.wait_for_timeout(4500)

        def act_15(pg, ctx):
            pg.goto(f"{FRONTEND_URL}/company/payroll/compensation", wait_until="networkidle")
            set_caption(pg, scene_by_id["15"]["caption_title"], scene_by_id["15"]["caption_text"], True)
            pg.wait_for_timeout(4500)
            nav_sidebar(pg, "/company/payroll/statutory")
            pg.wait_for_timeout(4200)
            nav_sidebar(pg, "/company/payroll")
            pg.wait_for_timeout(5000)

        def act_16(pg, ctx):
            pg.goto(f"{FRONTEND_URL}/company/performance", wait_until="networkidle")
            set_caption(pg, scene_by_id["16"]["caption_title"], scene_by_id["16"]["caption_text"], True)
            pg.wait_for_timeout(5000)
            nav_sidebar(pg, "/company/training")
            pg.wait_for_timeout(4800)

        def act_17(pg, ctx):
            pg.goto(f"{FRONTEND_URL}/company/dashboard", wait_until="networkidle")
            set_caption(pg, scene_by_id["17"]["caption_title"], scene_by_id["17"]["caption_text"], True)
            pg.wait_for_timeout(4500)
            for tab_name in ("Workforce", "Attendance", "Leave", "Payroll", "Recruitment", "Performance & Training"):
                tb = pg.get_by_role("button", name=tab_name).first
                if tb.count() > 0:
                    tb.click()
                    pg.wait_for_timeout(3800)
                    pg.evaluate("window.scrollBy({top: 240, behavior: 'smooth'})")
                    pg.wait_for_timeout(2000)
                    pg.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
                    pg.wait_for_timeout(700)

        def act_18(pg, ctx):
            pg.goto(f"{FRONTEND_URL}/company/dashboard", wait_until="networkidle")
            set_caption(pg, scene_by_id["18"]["caption_title"], scene_by_id["18"]["caption_text"], True)
            pg.wait_for_timeout(4800)
            highlight(pg, ".r2s-stat-card")
            pg.wait_for_timeout(4500)

        def act_19(pg, ctx):
            card_png = LAUNCH_SHOT_DIR / "_tmp_card19.png"
            render_html_card_to_png(
                p,
                build_brand_card_html(
                    f"{BRAND_NAME} HR — One Platform. Every People Process.",
                    "Simplify HR. Empower People. Accelerate Growth.",
                    "Thank You for Watching",
                    logo_uri,
                ),
                card_png,
            )
            pg.goto(card_png.as_uri(), wait_until="load")
            pg.wait_for_timeout(4500)
            card_png.unlink(missing_ok=True)

        actions = {
            "01": (act_01, None, False),
            "02": (act_02, None, False),
            "03": (act_03, ceo_state, True),
            "04": (act_04, hr_state, True),
            "05": (act_05, hr_state, True),
            "06": (act_06, hr_state, True),
            "07": (act_07, hr_state, True),
            "08": (act_08, hr_state, True),
            "09": (act_09, hr_state, True),
            "10": (act_10, hr_state, True),
            "11": (act_11, hr_state, True),
            "12a": (act_12a, None, True),
            "12b": (act_12b, ajay_state, True),
            "12c": (act_12c, ajay_state, True),
            "12d": (act_12d, meera_state, True),
            "12e": (act_12e, ajay_state, True),
            "13": (act_13, hr_state, True),
            "14": (act_14, hr_state, True),
            "15": (act_15, hr_state, True),
            "16": (act_16, hr_state, True),
            "17": (act_17, hr_state, True),
            "18": (act_18, ceo_state, True),
            "19": (act_19, None, False),
        }

        for sc in scenes:
            sid = sc["id"]
            a_meta = audio_by_id[sid]
            audio_dur = a_meta["duration_seconds"]
            audio_mp3 = LAUNCH_AUDIO_DIR / a_meta["audio_file"]
            action_fn, st, use_title_card = actions[sid]

            title_dur = 4.5 if use_title_card else 0.0
            nar_delay_ms = 4500 if use_title_card else 1200
            target_live_dur = audio_dur + (6.0 if use_title_card else 5.0)

            shot_path = LAUNCH_SHOT_DIR / f"launch_{sid}_{sc['slug']}.png"
            raw_webm = LAUNCH_REC_DIR / f"raw_launch_{sid}_{sc['slug']}.webm"
            live_mp4 = LAUNCH_REC_DIR / f"_live_{sid}.mp4"
            title_mp4 = LAUNCH_REC_DIR / f"_title_{sid}.mp4"
            clip_mp4 = LAUNCH_REC_DIR / f"clip_{sid}.mp4"

            if selected_arg and sid not in selected_arg and clip_mp4.exists():
                clip_dur = get_duration(ffmpeg_exe, clip_mp4)
                print(f"[REUSE] Clip {sid}: {sc['module']} ({clip_dur:.1f}s)")
            else:
                print(f"[RECORD] Clip {sid}: {sc['module']} (audio {audio_dur:.1f}s + card {title_dur:.1f}s)...")
                if use_title_card:
                    make_title_clip(p, ffmpeg_exe, sc["title_card"], sc["title_sub"], sc["module"], logo_uri, title_mp4, dur=title_dur)
                else:
                    title_mp4 = None

                live_dur = capture_live_screen(p, sc, target_live_dur, action_fn, shot_path, raw_webm, live_mp4, ffmpeg_exe, storage_state=st)
                total_scene_dur = title_dur + live_dur
                mux_synced_scene(ffmpeg_exe, title_mp4, live_mp4, audio_mp3, bgm_mp3, nar_delay_ms, total_scene_dur, clip_mp4)
                if title_mp4:
                    title_mp4.unlink(missing_ok=True)
                live_mp4.unlink(missing_ok=True)
                clip_dur = get_duration(ffmpeg_exe, clip_mp4)
                print(f"  -> Synced {clip_mp4.name}: {clip_dur:.2f}s")

            nar_start = cursor_time + (nar_delay_ms / 1000.0)
            nar_end = nar_start + audio_dur
            timing_rows.append(
                {
                    "id": sid,
                    "module": sc["module"],
                    "scene_start": round(cursor_time, 2),
                    "scene_end": round(cursor_time + clip_dur, 2),
                    "narration_start": round(nar_start, 2),
                    "narration_end": round(nar_end, 2),
                    "duration": round(clip_dur, 2),
                }
            )
            cursor_time += clip_dur
            clip_paths.append(clip_mp4)

    # Concatenate all 23 synced segments into final launch MP4
    concat_txt = LAUNCH_REC_DIR / "_launch_concat.txt"
    concat_txt.write_text("\n".join(f"file '{cp.as_posix()}'" for cp in clip_paths), encoding="utf-8")
    final_mp4 = FINAL_DIR / f"{BRAND_NAME.lower()}_hr_product_demo.mp4"
    subprocess.run(
        [ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", "-movflags", "+faststart", str(final_mp4)],
        capture_output=True,
        check=True,
    )
    concat_txt.unlink(missing_ok=True)
    total_final_dur = get_duration(ffmpeg_exe, final_mp4)

    # Copy ONLY the Full Launch Video into Help & Learning (`full-product-tour.mp4`) and update ONLY `FULL_TOUR` in manifest.json
    PUBLIC_VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    tour_mp4 = PUBLIC_VIDEO_DIR / "full-product-tour.mp4"
    shutil.copy2(final_mp4, tour_mp4)

    manifest_path = PUBLIC_VIDEO_DIR / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        from datetime import datetime, timezone as dt_tz
        now_iso = datetime.now(dt_tz.utc).isoformat()
        for entry in manifest.get("videos", []):
            if entry.get("module_code") == "FULL_TOUR":
                entry["subtitle"] = "Updated MedAxis Case Study (~20 min): Full Lifecycle, Expanded My ESS, Manager Approval, Payroll & HR Analytics"
                entry["duration_seconds"] = round(total_final_dur, 1)
                entry["updated_at"] = now_iso
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # Save exact observed timing log
    (DEMO_ROOT / "storyboard" / "launch_timing_verified.json").write_text(
        json.dumps({"total_duration_seconds": round(total_final_dur, 2), "scenes": timing_rows}, indent=2),
        encoding="utf-8",
    )

    medaxis = Tenant.objects.get(company_name="MedAxis Healthcare Solutions Pvt. Ltd.")
    final_emp_count = Employee.unscoped_objects.filter(tenant=medaxis).count()
    print(f"[FINAL LAUNCH VIDEO] {final_mp4} | Duration: {total_final_dur:.1f}s ({total_final_dur/60:.2f} min)")
    print(f"[MEDAXIS PERSISTED] {medaxis.tenant_code} | Final Employees: {final_emp_count}")


if __name__ == "__main__":
    main()
