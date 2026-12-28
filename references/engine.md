# Engine guide

Everything renders with `python3 + numpy + pycairo + ffmpeg`. Voiceovers can be generated directly with `scripts/tts.py` (Edge-TTS neural voices with exact `WordBoundary` sync, optional OpenAI TTS, or offline `espeak-ng`) or supplied as any MP3/WAV.

## Commands

| Command | Does |
|---|---|
| `python3 SKILL/scripts/doctor.py` | Checks `ffmpeg`, `pycairo`, `numpy`, TTS backends, fonts, presets, and speed |
| `python3 SKILL/scripts/new_film.py <style> work [--preset ...]` | Creates `work/film.py` (`water \| documentary \| stickman \| empire \| motion \| shorts`) |
| `python3 SKILL/scripts/tts.py work/script.txt --out work/voice.mp3 --timing work/timing.json --srt work/captions.srt --voice hinglish-male` | Generates voiceover MP3 + exact word-level `timing.json` + optional `.srt` |
| `python3 SKILL/scripts/align.py voice.mp3 work/script.txt --out work/timing.json [--srt captions.srt] [--asr]` | Sentence + word timings from a user-provided voiceover |
| `python3 film.py storyboard [--preset ...]` | One frame per scene -> `storyboard.png`, plus a scene table |
| `python3 film.py stills 3,8.5,12 [--preset shorts-1080p] [--safe-guide]` | Renders PNG stills + `sheet.png` (optional Shorts safe-zone overlay) |
| `python3 film.py thumb [--time 4.0] [--title "..."] [--sub "..."]` | Generates a `1280x720` YouTube thumbnail PNG |
| `python3 film.py all --out final.mp4 [--preset yt-1080p\|yt-4k\|shorts-1080p] [--fps 60] [--reframe native\|cover\|fit] [--captions pop\|karaoke\|pill\|minimal\|off]` | Full render + audio mix + loudness normalization + `qc_sheet.jpg` |
| `python3 film.py render` / `audio` / `mux` | Run steps individually; `--redo 42-50` re-renders only those seconds |

## Export Presets (`PRESETS`)

| Preset | Resolution | FPS | Use for |
|---|---|---|---|
| `yt-720p` | `1280x720` | 30 | Fast drafts & previews |
| `yt-1080p` | `1920x1080` | 30 | Standard YouTube HD |
| `yt-1080p60` | `1920x1080` | 60 | Smooth 60fps YouTube motion graphics |
| `yt-4k` | `3840x2160` | 30 | Crisp 2x native vector 4K YouTube |
| `yt-4k60` | `3840x2160` | 60 | Flagship 4K 60fps YouTube |
| `shorts-1080p` / `reels-1080p` | `1080x1920` | 30 | YouTube Shorts / Instagram Reels |
| `shorts-60` | `1080x1920` | 60 | 60fps vertical Shorts |
| `shorts-4k` | `2160x3840` | 30 | 4K vertical Shorts |
| `square-1080p` | `1080x1080` | 30 | Square feed video |

### Repurposing 16:9 -> 9:16 Shorts
Run any 16:9 film with `--preset shorts-1080p --reframe cover` (crops/tracks `focus_x` per scene) or `--reframe fit` (blurred darkened backdrop + centered 16:9 stage + native Shorts captions underneath).

## Built-in TTS Voices & Captions

- **Voice presets (`scripts/tts.py --list-voices`)**: `hinglish-male` (`en-IN-PrabhatNeural`), `hinglish-female` (`en-IN-NeerjaNeural`), `hindi-male` (`hi-IN-MadhurNeural`), `hindi-female` (`hi-IN-SwaraNeural`), `en-male`, `en-female`, `uk-male`, `doc-deep`, `openai-onyx`, `openai-nova`, `offline-en`, `offline-hi`.
- **Animated Captions (`film.captions(T, style="pop")`)**: `pop` (dynamic word pop with stroke), `karaoke` (sweeping highlight box), `pill` (glass pill bar), `minimal` (editorial subtitle), `off`. Export `.srt` via `film.export_srt(T, "captions.srt")`.

## Advanced Motion, Particles & Transitions

- **Camera (`Cam`)**: `Cam(keys, hand=4, bounds="auto")`, `Cam.ken_burns(dur, z0, z1, p0, p1)`, `cam.shake(t0, amp, dur)`, `cam.trauma(t0, amount, dur, amp, rot_deg)`, `parallax_layer(ctx, cam, t, depth, fn)`.
- **Particles (`Particles`)**: `Particles(kind, count, seed, box, colors, scale).draw(ctx, t, t0)` with kinds `dust`, `snow`, `embers`, `sparks`, `rain`, `confetti`, `bubbles`, `speedlines`, `stars`. Also `shockwave(ctx, x, y, t, t0)` and `motion_trail(ctx, draw_at, t)`.
- **Transitions (`trans=`)**: `cut`, `fade`, `dip`, `white`, `whip`, `whipr`, `whip_up`, `whip_down`, `push`, `slide_up`, `slide_down`, `wipe`, `ink_wipe`, `iris`, `zoom`, `zoom_in`, `zoom_out`, `glitch`, `split`.

## Audio Recipes & Beds

- **New YouTube SFX**: `sub_drop`, `swipe`, `sparkle`, `chime`, `notify`, `camera`, `vinyl`, `bass_hit`, `type_hit`, `rewind`, `level_up` (plus all 30 original SFX & CC0 foley samples).
- **New BGM Beds**: `lofi`, `synthwave`, `tech`, `mystery`, `cinematic` (plus `underwater`, `surface`, `wind`, `room`, `air`, `rain`, `night`, `street`, `battle`, `fire`, `projector`, `drone`, `pulse`, `warm`, `sad`, `tense`, `hopeful`, `epic`).
- `film.music_file(path, gain=0.25, loop=True, fade_in=1.2, fade_out=2.0)` automatically loops and crossfades user music and ducks smoothly under voiceover via lookahead sidechain envelope following.
