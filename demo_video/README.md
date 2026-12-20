# HRM SaaS Product Demonstration Video — R2 Tech Solutions

Self-contained product demonstration production pipeline using the live application frontend and backend without altering any business logic, database schema, or APIs.

## Directory Structure

- `demo_video/final/` — Final Full HD (`1920 × 1080`, 30 FPS, MP4) demonstration video.
- `demo_video/scripts/` — Narration scripts (`narration_scripts.py`, `complete_narration_script.md`), Stage 3 audio builder (`build_audio.py`), and Stages 4–7 Full HD video producer (`produce_full_demo.py`).
- `demo_video/audio/` — Generated per-scene voice-over MP3 clips and `audio_manifest.json`.
- `demo_video/screenshots/` — Key `1920 × 1080` PNG frames captured for each demonstrated module.
- `demo_video/recordings/` — Raw Playwright `1920 × 1080` per-scene screen recordings.
- `demo_video/assets/` — Brand SVG logo, opening/closing title card graphics, and corporate ambient BGM (`corporate_bgm.mp3`).
- `demo_video/storyboard/` — Stage 1 implemented-module inventory, excluded-modules record, and scene storyboard.

## Configuration & Voice Setup

No paid API key is required by default. Narration is generated via **Microsoft Edge Neural TTS (`edge-tts`)** using **`en-GB-SoniaNeural`** (British-International English Female, calm corporate delivery at ~115–130 WPM).

Optional environment variables before running the scripts:

```powershell
$env:HR_PRODUCT_BRAND="R2S"                 # Configurable product brand title shown in Opening/Closing cards
$env:HR_PRODUCT_TTS_NAME="R two S"          # Spoken pronunciation of brand name
$env:HR_TTS_VOICE="en-GB-SoniaNeural"       # Alternative voices: en-GB-LibbyNeural, en-US-JennyNeural, en-AU-NatashaNeural
$env:HR_TTS_RATE="-15%"                     # Adjust speaking pace (~120 WPM)
```

> **Optional Paid Cloud TTS:** If switching to Azure Speech, OpenAI TTS, or ElevenLabs in future, set credentials via environment variables (`AZURE_SPEECH_KEY`, `OPENAI_API_KEY`, or `ELEVENLABS_API_KEY`) outside source control and swap the synthesis call in `demo_video/scripts/build_audio.py`.

## Regenerating the Full Demonstration Video

Ensure both local dev servers are running (`http://127.0.0.1:8000` and `http://localhost:5173`), then run:

```powershell
# Stage 2 & 3: Generate narration script markdown, female voice-over clips, and soft corporate BGM
backend\.venv\Scripts\python.exe demo_video\scripts\build_audio.py

# Stages 4–7: Capture isolated 1920x1080 demo workflows, add titles/captions/highlights, and render MP4
backend\.venv\Scripts\python.exe demo_video\scripts\produce_full_demo.py
```

The production script creates an isolated ephemeral demo company (`Northstar Dynamics Pvt Ltd`), records every module cleanly with fictional sample employees, removes the ephemeral company afterward so live data stays untouched, and outputs `demo_video/final/r2s_hr_product_demo.mp4`.
