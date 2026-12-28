# 2D Animation YouTube Studio (Agent Skill + Python Motion Engine)

A code-driven 2D animation studio skill for AI coding agents (**Antigravity**, **Gemini Skills**, **Claude Code**, **Codex**). Generates complete **16:9 YouTube (720p / 1080p / 4K, 30 & 60 fps)** and **9:16 YouTube Shorts / Reels** animated videos from Python + PyCairo + NumPy + FFmpeg — with **built-in neural TTS**, **word-level synced animated captions**, **5 visual styles**, **deterministic particles**, **19 transitions**, **auto-looping BGM with lookahead sidechain ducking**, and **YouTube thumbnail generation**.

Upgraded from the MIT-licensed [TechCM Creative `2d-animation`](https://github.com/krishnagoswami52/2d-animation) skill, incorporating word-by-word Shorts caption workflows inspired by [gemini-animation-skills](https://github.com/YagYk/gemini-animation-skills).

---

## Features

- **5 Complete 2D Animation Styles**
  1. **2D Water (`techcm.water`)** — flat-vector sea creatures, caustics, top-down shadows, amber wireframes, navy blueprint HUD, cream journal cards.
  2. **Documentary Board (`techcm.board`, `techcm.vintage`)** — 5000x4100 evidence board camera glide, pinned docs/photos, red string, marker circles/highlights, rubber stamps, 12fps silent vintage inserts.
  3. **Stickman Story (`techcm.stick`)** — two-bone IK limbs, planted-foot walks, facial expressions, rim lighting, dusk/night/park/office sets, wet reflections.
  4. **Empire History Maps (`techcm.empire`, `techcm.geo`)** — offline Natural Earth coastlines (with official India outline & states), ink-spread territories, campaign arrows, battles, rolling years, illustrated rulers/armies.
  5. **Motion Graphics & Explainers (`techcm.motion`)** — masked kinetic typography, self-drawing spline line charts, staggered bar charts, KPI stat cards, progress rings, icon callout cards, checklists, responsive comparison splits, lower thirds.

- **Built-in TTS + Word-Level Sync & Animated Captions**
  - Free Microsoft Edge neural voices (`en-IN-PrabhatNeural`, `en-IN-NeerjaNeural`, `hi-IN-MadhurNeural`, `hi-IN-SwaraNeural`, `en-US-AndrewMultilingualNeural`, etc.) capturing millisecond **`WordBoundary`** timestamps directly into `timing.json`.
  - Optional OpenAI TTS + Whisper word alignment (`OPENAI_API_KEY`) and 100% offline `espeak-ng` fallback.
  - 4 animated caption styles (`pop`, `karaoke`, `pill`, `minimal`) + `.srt` export (`captions.srt`).

- **Dual Export Presets + 16:9 to 9:16 Smart Reframe**
  - `yt-720p`, `yt-1080p`, `yt-1080p60`, `yt-4k` (`3840x2160` true 2x vector render), `yt-4k60`, `shorts-1080p` (`1080x1920`), `shorts-60`, `shorts-4k`, `reels-1080p`, `square-1080p`.
  - Repurpose any 16:9 film directly into vertical Shorts via `--preset shorts-1080p --reframe cover` (or `fit`) with automatic Shorts safe-area captions.

- **Advanced Motion & Audio Engine**
  - `Cam` with keyframed log-zoom, handheld `fbm` drift, `Cam.ken_burns()`, impact `trauma()` shake, and `parallax_layer()`.
  - `Particles` emitter (`dust`, `snow`, `embers`, `sparks`, `rain`, `confetti`, `bubbles`, `speedlines`, `stars`), `shockwave()`, and `motion_trail()`.
  - 19 scene transitions (`cut`, `fade`, `dip`, `white`, `whip`, `whipr`, `whip_up`, `whip_down`, `push`, `slide_up`, `slide_down`, `wipe`, `ink_wipe`, `iris`, `zoom`, `zoom_in`, `zoom_out`, `glitch`, `split`).
  - Lookahead sidechain voiceover ducking, auto-looping crossfaded `music_file()`, 40+ SFX recipes (including `sub_drop`, `swipe`, `sparkle`, `chime`, `notify`, `bass_hit`, `level_up`), and 23 procedural BGM/ambience beds (including `lofi`, `synthwave`, `tech`, `mystery`, `cinematic`), normalized to `-14 LUFS`.

---

## Quick Start

### 1. Install Dependencies
```bash
sudo apt-get install -y ffmpeg pkg-config libcairo2-dev
pip install -r requirements.txt
python3 scripts/doctor.py
```

### 2. Generate Voiceover + Word Timings + Render a Demo
```bash
# Run the 16:9 Motion Explainer demo (auto-generates TTS + synced karaoke captions)
python3 examples/motion_youtube_demo.py all --out motion_youtube.mp4

# Export the exact same film in 4K UHD or reframed 9:16 Shorts!
python3 examples/motion_youtube_demo.py all --preset yt-4k --out motion_youtube_4k.mp4
python3 examples/motion_youtube_demo.py all --preset shorts-1080p --reframe cover --captions pop --out motion_short.mp4

# Generate a 1280x720 YouTube thumbnail
python3 examples/motion_youtube_demo.py thumb --time 2.8 --title "CODE TO 4K YOUTUBE" --sub "2D MOTION STUDIO"

# Run the native 9:16 Vertical Shorts demo
python3 examples/shorts_vertical_demo.py all --out shorts_demo.mp4
```

### 3. Create Your Own Video
```bash
python3 scripts/new_film.py motion my_video --preset yt-1080p
python3 scripts/tts.py my_video/script.txt --out my_video/voice.mp3 --timing my_video/timing.json --srt my_video/captions.srt --voice hinglish-male
python3 my_video/film.py stills 1.5,4.0,7.5 --safe-guide
python3 my_video/film.py all --out my_video/final.mp4
```

### 4. Install as a Skill
- **Antigravity / Gemini Skills:** Upload `2d-animation-studio.zip` (where `SKILL.md` is at the archive root) or place this folder in `.agents/skills/2d-animation-studio/`.
- **Tests:** `python3 -m unittest -v tests/test_studio.py`

---

## Credits & Licence
Released under the **MIT License** (`LICENSE.txt`). See `references/credits.md` and `licenses/` for third-party bundled font, geography, and CC0 sound-effect attributions.
