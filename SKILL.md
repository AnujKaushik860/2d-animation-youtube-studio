---
name: 2d-animation-studio
description: Pro 2D Animation YouTube Studio. Creates finished 1080p/4K 16:9 YouTube videos and 9:16 YouTube Shorts/Reels entirely from Python code in five styles (2D Water, Documentary Evidence Board, Stickman Story, Empire History Maps, and Motion Graphics & Explainers) with built-in neural TTS voiceover, word-level audio sync, animated captions, deterministic particle systems, 19 transitions, and sidechain audio mixing. Use when the user asks for a 2D animation, a YouTube explainer video, a YouTube Short/Reel, a stickman or documentary video, a history map video, voiceover+captions generation, or types @2d-animation-studio.
---

# TechCM Creative — Pro 2D Animation YouTube Studio

One studio skill, **five visual styles**, **dual 16:9 (720p/1080p/4K) & 9:16 Shorts/Reels** presets, **built-in neural TTS + exact word-level sync**, **animated captions (`pop`, `karaoke`, `pill`, `minimal`)**, **deterministic particle emitters**, **19 transitions**, and **lookahead sidechain audio ducking**.

## Opening banner

The first line of your first reply when starting a new video project with this skill is:

# **TECHCM CREATIVE - 2D ANIMATION YOUTUBE STUDIO**

## The five styles

| # | Style | What it looks like | Engine module | Style guide |
|---|---|---|---|---|
| 1 | **2D Water Animation** | Flat vector sea creatures in lit water, top-down shots, amber wireframe size comparisons, navy blueprint HUD, journal cards | `techcm.water` | `references/style-water.md` |
| 2 | **Documentary** | One camera gliding over an evidence board: pinned photos, documents, maps, red string, marker circles, stamps, vintage film inserts | `techcm.board`, `techcm.vintage` | `references/style-documentary.md` |
| 3 | **Stickman** | Stick characters with planted-foot IK walks and expressions in lit dusk sets with rim light, rain, and wet reflections | `techcm.stick` | `references/style-stickman.md` |
| 4 | **Empire** | Living parchment map with real coastlines (official India outline), spreading ink territories, campaign arrows, battles, rolling years, and illustrated ruler/army scenes | `techcm.empire`, `techcm.geo` | `references/style-empire.md` |
| 5 | **Motion Graphics** | Modern YouTube explainers: kinetic masked typography, self-drawing spline & bar charts, KPI stat cards, progress rings, icon callouts, checklists, comparison splits, lower thirds | `techcm.motion` | `references/style-motion.md` |

## The pipeline

Follow the stages in order (skip stages the user already specified):

### Stage 1 — Format & Style
Ask which **style** (1–5) and **format preset** they want:
- `yt-1080p` (`1920x1080` 30fps) or `yt-4k` / `yt-4k60` (`3840x2160` native 2x vector!)
- `shorts-1080p` / `shorts-60` (`1080x1920` 9:16 YouTube Shorts / Reels)

### Stage 2 — Viral Topic Suggestions
Read `references/topics-playbook.md`. Search the web for outliers and trending stories in the chosen niche, then suggest **6 verified topics** in a table (title, hook, why now, clickable source) plus "or tell me your own topic".

### Stage 3 — Length & Language
Confirm length (`30-45s Shorts`, `1 min`, `3 min`, or `6 min`), narration language (Hinglish Roman script by default, Hindi Devanagari, or English), and voice/caption preferences (`hinglish-male`, `hinglish-female`, `hindi-male`, `en-male`, `en-female`, or user-uploaded MP3; captions: `pop`, `karaoke`, `pill`, `minimal`, or `off`).

### Stage 4 — Script & Voiceover Generation
Read `references/script-playbook.md` and the chosen style guide. Search to verify facts.
1. Write `work/script.txt` (pure spoken words, numbers spelled as spoken) and show the **Shot Plan** + **Sources**.
2. Generate the voiceover + exact word-level timestamps directly with built-in TTS (or align a user-uploaded MP3):
   - **Built-in TTS:** `python3 SKILL/scripts/tts.py work/script.txt --out work/voice.mp3 --timing work/timing.json --srt work/captions.srt --voice hinglish-male`
   - **User-uploaded MP3:** `python3 SKILL/scripts/align.py voice.mp3 work/script.txt --out work/timing.json --srt work/captions.srt`

### Stage 5 — Build, Check Stills & Render
Read `references/engine.md`, `references/motion-craft.md`, and `references/voiceover-and-sound.md`:
1. **Check machine:** `python3 SKILL/scripts/doctor.py`
2. **Scaffold project:** `python3 SKILL/scripts/new_film.py <water|documentary|stickman|empire|motion|shorts> work --preset <preset>`
3. **Write `work/film.py`:** Pin every scene & animation beat to `T[i].start` and `T.at("spoken phrase")`. Add `film.voice("voice.mp3")`, `film.captions(T, style="pop")`, `Particles(...)`, `Cam`, SFX cues, and BGM beds.
4. **Verify stills first:** `python3 work/film.py stills t1,t2,... --safe-guide` and visually inspect `sheet.png`! Fix any overlapping text or cropped elements before full rendering.
5. **Render & Thumbnail:**
   - `python3 work/film.py all --out final.mp4` (resumable chunked rendering!)
   - `python3 work/film.py thumb --time <t> --title "..." --sub "..." --out thumbnail.png`
   - Optional Shorts repurposing from a 16:9 film: `python3 work/film.py all --preset shorts-1080p --reframe cover --captions pop --out final_shorts.mp4`

### Stage 6 — Quality Check & Delivery
Inspect `qc_sheet.jpg` and `thumbnail.png` visually against the style checklist. Deliver the final MP4, `.srt` subtitles, thumbnail, audio mix metrics (noting honestly that loudness/RMS were measured, not heard), and 3 title suggestions.

## Rules that hold in every style
- **Consistency & pure determinism:** Every frame is a pure function of `t` (use `rng(seed)` and `noise1()`, never `random`).
- **Motion quality:** Nothing frozen; use `kf()`, `seg()`, `stagger()`, `back_out`, `spring()`, `Particles`, and `Cam` drift/zoom.
- **Facts & Care:** Real verified stories only; respect religious/community sensitivities; never draw holy figures; use `techcm.geo` for India's official outline.
- **Safe area:** Keep labels inside `safe_rect()` (especially bottom 22% and right 12% in 9:16 Shorts).

## Reference index
- `references/engine.md` — CLI commands, presets, TTS, captions, particles, transitions, camera, audio recipes
- `references/style-water.md`, `style-documentary.md`, `style-stickman.md`, `style-empire.md`, `style-motion.md`
- `references/topics-playbook.md`, `script-playbook.md`, `motion-craft.md`, `voiceover-and-sound.md`, `credits.md`
