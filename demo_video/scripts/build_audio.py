"""
Stage 3 — Generate British-International Female voice-over clips (`en-GB-SoniaNeural`)
and a soft, copyright-free corporate ambient instrumental music track (`corporate_bgm.wav`).
"""

import asyncio
import json
import math
import os
import re
import struct
import subprocess
import sys
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg

SCRIPT_DIR = Path(__file__).resolve().parent
DEMO_ROOT = SCRIPT_DIR.parent
AUDIO_DIR = DEMO_ROOT / "audio"
ASSETS_DIR = DEMO_ROOT / "assets"
STORYBOARD_DIR = DEMO_ROOT / "storyboard"

sys.path.insert(0, str(SCRIPT_DIR))
from narration_scripts import BRAND_NAME, BRAND_SPOKEN, get_scenes, write_script_markdown

TTS_VOICE = os.environ.get("HR_TTS_VOICE", "en-GB-SoniaNeural")
TTS_RATE = os.environ.get("HR_TTS_RATE", "-4%")


def get_duration(ffmpeg_exe: str, path: Path) -> float:
    proc = subprocess.run([ffmpeg_exe, "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr)
    if not m:
        return 10.0
    h, mn, sc = m.groups()
    return int(h) * 3600 + int(mn) * 60 + float(sc)


def generate_soft_corporate_bgm(out_wav: Path, duration_sec: float = 620.0):
    """
    Synthesize a warm, gentle, unobtrusive corporate ambient chord pad
    (C major 7 -> G major 6 -> A minor 9 -> F major 7 loop, softly low-passed).
    Zero external copyright or internet dependencies.
    """
    sample_rate = 22050
    total_samples = int(sample_rate * duration_sec)
    chords = [
        [261.63, 329.63, 392.00, 493.88],  # Cmaj7
        [196.00, 293.66, 329.63, 392.00],  # G6
        [220.00, 329.63, 392.00, 493.88],  # Am9
        [174.61, 261.63, 329.63, 440.00],  # Fmaj7
    ]
    bar_sec = 4.0
    bar_samples = int(bar_sec * sample_rate)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)

        chunk_size = sample_rate * 4
        for start in range(0, total_samples, chunk_size):
            end = min(total_samples, start + chunk_size)
            frames = bytearray()
            for i in range(start, end):
                t = i / sample_rate
                chord_idx = (i // bar_samples) % len(chords)
                bar_pos = (i % bar_samples) / bar_samples
                # Smooth envelope per bar so chord transitions glide seamlessly
                env = math.sin(math.pi * bar_pos) ** 0.45
                notes = chords[chord_idx]
                val = 0.0
                for n_idx, freq in enumerate(notes):
                    weight = 0.28 / (1.0 + 0.3 * n_idx)
                    val += weight * math.sin(2.0 * math.pi * freq * t)
                # Subtle gentle octave shimmer
                val += 0.06 * math.sin(2.0 * math.pi * (notes[0] * 0.5) * t)
                # Smooth fade in/out at very start/end of track
                if t < 3.0:
                    env *= t / 3.0
                elif duration_sec - t < 4.0:
                    env *= max(0.0, (duration_sec - t) / 4.0)
                sample = int(max(-1.0, min(1.0, val * env * 0.26)) * 32767)
                frames.extend(struct.pack("<h", sample))
            wf.writeframes(bytes(frames))


async def build_all_audio():
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    STORYBOARD_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    # Save complete formatted narration script markdown
    write_script_markdown(SCRIPT_DIR / "complete_narration_script.md")

    scenes = get_scenes()
    report = []
    total_dur = 0.0
    total_words = 0

    for s in scenes:
        mp3_path = AUDIO_DIR / f"scene_{s['id']}_{s['slug']}.mp3"
        comm = edge_tts.Communicate(s["narration"], TTS_VOICE, rate=TTS_RATE)
        await comm.save(str(mp3_path))
        dur = get_duration(ffmpeg_exe, mp3_path)
        wc = len(s["narration"].split())
        wpm = round((wc / dur) * 60.0, 1) if dur > 0 else 0.0
        total_dur += dur
        total_words += wc
        print(f"[AUDIO] Scene {s['id']} ({s['slug']}): {dur:.1f}s | {wc} words | {wpm} WPM")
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
    print(f"[TOTAL AUDIO] {len(scenes)} scenes | {total_dur:.1f}s narration ({total_dur/60:.2f} min) | {total_words} words | avg {avg_wpm} WPM")

    # Generate subtle background music (reuse cached track if already generated)
    bgm_wav = ASSETS_DIR / "corporate_bgm.wav"
    bgm_mp3 = ASSETS_DIR / "corporate_bgm.mp3"
    if not bgm_mp3.exists() or get_duration(ffmpeg_exe, bgm_mp3) < total_dur + 30.0:
        print("[BGM] Synthesizing soft corporate instrumental bed...")
        generate_soft_corporate_bgm(bgm_wav, duration_sec=max(620.0, total_dur + 60.0))
        subprocess.run(
            [
                ffmpeg_exe, "-y", "-i", str(bgm_wav),
                "-af", "lowpass=f=1200,aecho=0.8:0.7:45:0.25",
                "-c:a", "libmp3lame", "-b:a", "128k",
                str(bgm_mp3),
            ],
            capture_output=True,
            check=True,
        )
        bgm_wav.unlink(missing_ok=True)
    print(f"[BGM READY] {bgm_mp3}")

    meta_path = AUDIO_DIR / "audio_manifest.json"
    meta_path.write_text(
        json.dumps(
            {
                "brand_name": BRAND_NAME,
                "brand_spoken": BRAND_SPOKEN,
                "tts_voice": TTS_VOICE,
                "tts_rate": TTS_RATE,
                "total_narration_seconds": round(total_dur, 2),
                "total_words": total_words,
                "average_wpm": avg_wpm,
                "bgm_file": str(bgm_mp3.relative_to(DEMO_ROOT)),
                "scenes": report,
            },
            indent=2,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    asyncio.run(build_all_audio())
