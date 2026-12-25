"""
Generate `en-GB-SoniaNeural` female narration MP3s for all scenes in
`launch_narration_scripts.py` under `demo_video/audio/launch/` and produce
`launch_audio_manifest.json` without altering existing module audio files.
"""

import asyncio
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import edge_tts
import imageio_ffmpeg

SCRIPT_DIR = Path(__file__).resolve().parent
DEMO_ROOT = SCRIPT_DIR.parent
LAUNCH_AUDIO_DIR = DEMO_ROOT / "audio" / "launch"

sys.path.insert(0, str(SCRIPT_DIR))
from launch_narration_scripts import BRAND_NAME, BRAND_SPOKEN, get_launch_scenes, write_launch_script_markdown

TTS_VOICE = os.environ.get("HR_TTS_VOICE", "en-GB-SoniaNeural")
TTS_RATE = os.environ.get("HR_LAUNCH_TTS_RATE", "+0%")


def get_duration(ffmpeg_exe: str, path: Path) -> float:
    proc = subprocess.run([ffmpeg_exe, "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr)
    if not m:
        return 10.0
    h, mn, sc = m.groups()
    return int(h) * 3600 + int(mn) * 60 + float(sc)


async def build_launch_audio():
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    LAUNCH_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    scenes = get_launch_scenes()
    write_launch_script_markdown(SCRIPT_DIR / "launch_narration_script.md", scenes)

    report = []
    total_dur = 0.0
    total_words = 0

    for s in scenes:
        mp3_path = LAUNCH_AUDIO_DIR / f"launch_{s['id']}_{s['slug']}.mp3"
        comm = edge_tts.Communicate(s["narration"], TTS_VOICE, rate=TTS_RATE)
        await comm.save(str(mp3_path))
        dur = get_duration(ffmpeg_exe, mp3_path)
        wc = len(s["narration"].split())
        wpm = round((wc / dur) * 60.0, 1) if dur > 0 else 0.0
        total_dur += dur
        total_words += wc
        print(f"[LAUNCH AUDIO] Scene {s['id']} ({s['slug']}): {dur:.1f}s | {wc} words | {wpm} WPM")
        report.append(
            {
                "id": s["id"],
                "slug": s["slug"],
                "module": s["module"],
                "audio_file": mp3_path.name,
                "duration_seconds": round(dur, 2),
                "word_count": wc,
                "wpm": wpm,
            }
        )

    avg_wpm = round((total_words / total_dur) * 60.0, 1) if total_dur > 0 else 0.0
    print(f"[TOTAL LAUNCH AUDIO] {len(scenes)} clips | {total_dur:.1f}s narration ({total_dur/60:.2f} min) | {total_words} words | avg {avg_wpm} WPM")

    manifest_path = LAUNCH_AUDIO_DIR / "launch_audio_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "brand_name": BRAND_NAME,
                "brand_spoken": BRAND_SPOKEN,
                "tts_voice": TTS_VOICE,
                "tts_rate": TTS_RATE,
                "total_narration_seconds": round(total_dur, 2),
                "total_words": total_words,
                "average_wpm": avg_wpm,
                "scenes": report,
            },
            indent=2,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    asyncio.run(build_launch_audio())
